// Un dibujo por tema, con los mismos colores planos y el mismo trazo que los bombos.
// Clases: s cielo, r rojo, o ocre, c azul, p papel, l solo línea, k relleno oscuro.
import { machine } from './figures.js';
const B = (x, y, r = 10, c = '') => `<circle class="b ${c}" cx="${x}" cy="${y}" r="${r}"/>`, P = (c, d) => `<path class="${c}" d="${d}"/>`, X = (x, y, s, z = 44) => `<text x="${x}" y="${y}" style="font-size:${z}px">${s}</text>`;
const man = (x, y, c, k = 1) => `<g transform="translate(${x} ${y}) scale(${k})"><circle class="p" r="17"/><path class="${c}" d="M-26 70V42Q-26 24-8 24H8Q26 24 26 42V70Z"/></g>`;
const cloth = P('r', 'M30 40H170V66Q158 82 146 66Q135 82 123 66Q112 82 100 66Q88 82 77 66Q65 82 54 66Q42 82 30 66Z');
const I = {
  billete: P('p', 'M18 50H182V84A16 16 0 0 0 182 116V150H18V116A16 16 0 0 0 18 84Z') + P('l', 'M136 58V142') + X(80, 116, '7') + B(159, 100, 12, 'on'),
  corona: P('o', 'M34 140 24 62 66 96 100 40 134 96 176 62 166 140Z') + P('c', 'M34 140H166V164H34Z') + B(24, 58, 9) + B(176, 58, 9) + B(100, 34, 11, 'on'),
  campana: P('o', 'M100 34C62 34 62 74 58 104 56 124 40 134 36 150H164C160 134 144 124 142 104 138 74 138 34 100 34Z') + P('l', 'M100 34V18') + B(100, 164, 13, 'on') + P('l', 'M22 72Q12 96 22 120M178 72Q188 96 178 120'),
  movil: '<rect class="c" x="54" y="16" width="92" height="166" rx="12"/><rect class="p" x="63" y="36" width="74" height="120"/>' + [[82, 60], [118, 60], [82, 96, 'on'], [118, 96], [82, 132], [118, 132, 'on']].map(([x, y, c]) => B(x, y, 12, c)).join(''),
  monedas: [[62, 150], [62, 128], [62, 106], [138, 150], [138, 128], [138, 106], [138, 84], [138, 62]].map(([x, y]) => `<ellipse class="o" cx="${x}" cy="${y}" rx="40" ry="15"/>`).join('') + B(62, 58, 13, 'on'),
  candado: P('l t', 'M66 92V66A34 34 0 0 1 134 66V92') + '<rect class="r" x="42" y="88" width="116" height="86"/><circle class="k" cx="100" cy="122" r="11"/>' + P('l', 'M100 124V148'),
  lupa: '<circle class="s" cx="86" cy="82" r="58"/>' + B(86, 82, 27) + X(86, 97, '6', 40) + P('l t', 'M128 126 172 172'),
  globo: '<circle class="s" cx="100" cy="98" r="74"/><ellipse class="l" cx="100" cy="98" rx="32" ry="74"/>' + P('l', 'M26 98H174M38 60H162M38 136H162') + B(74, 60, 11, 'on') + B(134, 98, 11, 'on') + B(84, 136, 11, 'on'),
  puesto: cloth + P('l', 'M42 78V172M158 78V172') + '<rect class="o" x="34" y="122" width="132" height="50"/><rect class="p" x="56" y="98" width="24" height="34"/><rect class="p" x="88" y="98" width="24" height="34"/><rect class="p" x="120" y="98" width="24" height="34"/>',
  fiesta: '<rect class="p" x="30" y="40" width="140" height="132"/><rect class="r" x="30" y="40" width="140" height="34"/>' + P('l', 'M66 26V52M134 26V52') + [0, 1, 2, 3, 4, 5, 6, 7].map(i => B(54 + i % 4 * 31, 102 + (i >> 2) * 38, 10, i === 6 ? 'on' : '')).join(''),
  tele: P('l', 'M100 52 70 18M100 52 132 18') + '<rect class="o" x="22" y="50" width="156" height="112" rx="10"/><rect class="s" x="36" y="64" width="98" height="84"/>' + B(64, 106, 13) + B(104, 106, 13, 'on') + '<circle class="k" cx="156" cy="82" r="8"/><circle class="k" cx="156" cy="108" r="8"/>' + P('l', 'M56 162v16M144 162v16'),
  luna: '<circle class="c" cx="100" cy="98" r="80"/>' + P('o', 'M112 34A66 66 0 1 0 158 130A54 54 0 0 1 112 34Z') + B(138, 72, 22) + X(138, 82, '17', 26),
  peña: man(48, 66, 's') + man(152, 66, 's') + man(100, 48, 'r', 1.25) + P('p', 'M58 138H142V152A8 8 0 0 0 142 168V182H58V168A8 8 0 0 0 58 152Z') + P('l', 'M86 144V176M114 144V176'),
  tabu: B(100, 98, 66) + X(100, 124, '13', 72) + P('l x', 'M48 150 152 46'),
  herradura: P('o', 'M40 40C18 112 44 176 100 176S182 112 160 40H126C146 100 134 140 100 140S54 100 74 40Z') + [[52, 74], [52, 112], [74, 148], [126, 148], [148, 112], [148, 74]].map(([x, y]) => `<circle class="k" cx="${x}" cy="${y}" r="5"/>`).join('') + B(100, 78, 14, 'on'),
  balanza: P('l t', 'M100 28V166') + P('l', 'M34 56H166M34 56 14 112M34 56 54 112M166 56 146 96M166 56 186 96') + P('o', 'M8 112H60Q52 138 34 138T8 112Z') + P('o', 'M140 96H192Q184 122 166 122T140 96Z') + P('c', 'M58 166H142V180H58Z') + B(34, 98, 12, 'on') + B(100, 28, 9),
  dados: '<g transform="rotate(-10 62 108)"><rect class="p" x="20" y="66" width="84" height="84" rx="8"/><circle class="k" cx="42" cy="88" r="7"/><circle class="k" cx="82" cy="88" r="7"/><circle class="k" cx="62" cy="108" r="7"/><circle class="k" cx="42" cy="128" r="7"/><circle class="k" cx="82" cy="128" r="7"/></g><g transform="rotate(12 146 82)"><rect class="r" x="106" y="42" width="78" height="78" rx="8"/>' + [[126, 62], [164, 62], [145, 81], [126, 100], [164, 100]].map(([x, y]) => `<circle class="w" cx="${x}" cy="${y}" r="7"/>`).join('') + '</g>',
  abaco: '<rect class="o" x="24" y="26" width="152" height="146"/><rect class="p" x="38" y="40" width="124" height="118"/>' + [62, 99, 136].map((y, i) => P('l', `M38 ${y}H162`) + [0, 1, 2, 3].map(j => B([[52, 74, 126, 148], [52, 104, 126, 148], [52, 74, 96, 148]][i][j], y, 10, i === 1 && j < 1 ? 'on' : '')).join('')).join(''),
  pueblo: [[56, 28], [100, 16], [146, 34], [78, 58], [124, 62]].map(([x, y], i) => B(x, y, 9, i === 1 || i === 3 ? 'on' : '')).join('') + P('p', 'M16 120H76V174H16Z') + P('r', 'M8 122 46 86 84 122Z') + P('s', 'M124 120H184V174H124Z') + P('r', 'M116 122 154 86 192 122Z') + P('o', 'M74 112H126V174H74Z') + P('c', 'M66 114 100 78 134 114Z') + P('k', 'M92 174V146H108V174Z'),
  antifaz: P('c', 'M14 72C44 48 78 54 100 72 122 54 156 48 186 72 190 116 164 142 134 138 116 136 108 124 100 112 92 124 84 136 66 138 36 142 10 116 14 72Z') + P('p', 'M40 92Q62 76 82 96 62 114 40 92ZM160 92Q138 76 118 96 138 114 160 92Z') + B(100, 168, 11, 'on'),
  maletin: P('l t', 'M72 62V44H128V62') + '<rect class="o" x="22" y="62" width="156" height="104" rx="6"/>' + P('l', 'M22 106H178') + '<rect class="p" x="88" y="96" width="24" height="22"/>' + P('p', 'M46 62 58 36 92 48 88 62Z'),
  medalla: P('c', 'M62 14H96L114 86H86Z') + P('r', 'M138 14H104L86 86H114Z') + '<circle class="o" cx="100" cy="128" r="50"/>' + X(100, 145, '1', 48),
  museo: P('o', 'M18 74 100 26 182 74Z') + P('p', 'M26 74H174V90H26Z') + [36, 72, 108, 144].map(x => `<rect class="p" x="${x}" y="90" width="20" height="66"/>`).join('') + P('c', 'M18 156H182V174H18Z') + B(100, 57, 9, 'on'),
  hospital: '<rect class="p" x="34" y="34" width="132" height="140"/><rect class="r" x="70" y="46" width="60" height="54"/>' + P('w', 'M94 54H106V67H119V79H106V92H94V79H81V67H94Z') + P('s', 'M48 112H70V134H48ZM130 112H152V134H130Z') + P('c', 'M84 174V126H116V174Z'),
  corazon: P('r', 'M100 128C40 92 44 40 74 36 90 34 98 46 100 56 102 46 110 34 126 36 156 40 160 92 100 128Z') + P('o', 'M14 128Q48 116 72 136H112Q122 146 110 152H80 120L166 126Q184 124 178 138L128 176H54L14 168Z'),
  birrete: P('p', 'M52 96V134Q100 164 148 134V96Z') + P('c', 'M100 44 188 84 100 124 12 84Z') + P('l', 'M100 84 164 98V142') + B(164, 152, 11, 'on'),
  teatro: P('s', 'M26 30H174V172H26Z') + P('r', 'M26 30H100Q96 96 46 120V172H26ZM174 30H100Q104 96 154 120V172H174Z') + P('o', 'M16 20H184V44Q170 56 156 44 142 56 128 44 114 56 100 44 86 56 72 44 58 56 44 44 30 56 16 44Z') + B(100, 150, 13),
  libro: P('p', 'M100 56Q62 34 18 48V156Q62 142 100 164 138 142 182 156V48Q138 34 100 56Z') + P('l', 'M100 56V164M36 74Q60 68 82 78M36 98Q60 92 82 102M36 122Q60 116 82 126') + B(142, 100, 20, 'on'),
  puente: P('s', 'M10 146H190V174H10Z') + P('o', 'M44 34H60V160H44ZM140 34H156V160H140Z') + P('l', 'M10 100Q34 92 52 40Q100 128 148 40Q166 92 190 100M76 78V112M100 86V112M124 78V112') + P('r', 'M10 110H190V124H10Z'),
  arbol: P('o', 'M90 116H110V174H90Z') + '<circle class="s" cx="68" cy="88" r="36"/><circle class="s" cx="132" cy="88" r="36"/><circle class="s" cx="100" cy="58" r="40"/>' + B(74, 84, 9, 'on') + B(116, 52, 9, 'on') + B(134, 96, 9, 'on') + P('l', 'M36 174H164'),
  torre: P('p', 'M50 66H150V174H50Z') + P('o', 'M38 28H60V44H76V28H92V44H108V28H124V44H140V28H162V70H38Z') + P('k', 'M82 174V136A18 18 0 0 1 118 136V174Z') + P('l', 'M66 96H84M112 112H130'),
  barco: P('l t', 'M100 24V132') + P('p', 'M106 32Q156 66 106 112Z') + P('r', 'M94 44Q48 72 94 108Z') + P('o', 'M26 130H174L150 164H50Z') + P('l', 'M10 176Q25 166 40 176T70 176T100 176T130 176T160 176T190 176'),
  cartel: '<rect class="c" x="44" y="22" width="112" height="154"/><rect class="p" x="56" y="34" width="88" height="24"/>' + B(100, 98, 28, 'on') + P('w', 'M58 144H142V150H58ZM70 158H130V164H70Z'),
  grabado: '<rect class="o" x="18" y="36" width="164" height="128"/><rect class="p" x="34" y="52" width="132" height="96"/>' + P('s', 'M34 148 74 90 104 128 126 102 166 148Z') + B(136, 78, 11, 'on'),
};
const BY = {
  origin_foundation: 'billete', mechanic_innovation: '*gravity_pick_drum', royal_charter_law: 'corona', cultural_tradition: 'campana', modernization: 'movil', financial_milestone: 'monedas', prohibition_reform: 'candado', scandal_anomaly: 'lupa', supranational_launch: 'globo',
  street_vendor_culture: 'puesto', annual_super_draw: 'fiesta', broadcast_culture: 'tele', dream_numerology: 'luna', collective_syndication: 'peña', number_taboo_superstition: 'tabu', draw_ceremony_ritual: '*manual_blind_urn_historical', lucky_store_pilgrimage: 'herradura',
  economic_natural_experiments: 'balanza', bizarre_coincidences_and_crowd_psychology: 'dados', syndicate_and_math_arbitrage: 'abaco', collective_windfalls_and_villages: 'pueblo', mechanical_bias_and_randomness: '*pneumatic_air_mix', proven_criminal_rigging: 'antifaz', governance_or_procurement_corruption: 'maletin', alleged_rigging_no_conviction: 'lupa', broadcast_error_or_coincidence: 'tele', money_laundering_and_compliance: 'monedas',
  olympics_sports_infrastructure: 'medalla', museum_heritage: 'museo', hospitals_healthcare: 'hospital', social_welfare_disability: 'corazon', higher_education: 'birrete', performing_arts_culture: 'teatro', public_education_scholarships: 'libro', bridges_transport_public_works: 'puente', parks_environment_conservation: 'arbol', urban_fortifications: 'torre', colonial_settlement_statecraft: 'barco',
  civic_monument: 'museo', historical_ticket: 'billete', street_vendor_retail: 'puesto', historical_art_engraving: 'grabado', modern_ticket: 'movil', draw_ceremony: '*manual_blind_urn_historical', draw_machine: '*pneumatic_air_mix', historical_broadside: 'cartel',
  public_finance_regressivity: 'balanza', demand_jackpot_design: 'monedas', history_sociology_culture: 'libro', behavioral_number_selection: 'luna', statistical_randomness_forensics: 'dados', combinatorics_syndicates_arbitrage: 'abaco',
};
// Un dibujo por su nombre.
export const sketch = n => !n ? '' : n[0] === '*' ? machine(n.slice(1)) : I[n] ? `<svg class="machine" viewBox="0 0 200 198" aria-hidden="true">${I[n]}</svg>` : '';
export const icon = k => sketch(BY[k]);
// Cabecera de una fila: dibujo y, al lado, la fecha o el sitio.
export const mark = (k, html) => { const s = icon(k); return s ? `<time class="ic">${s}<span>${html}</span></time>` : `<time>${html}</time>`; };
