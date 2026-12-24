"""Exporta data/db/lottery_atlas.duckdb a los JSON/TSV estáticos que lee la web.

Uso (desde la raíz del repo):  .venv/bin/python web/tools/export_data.py
Nada se inventa ni se rellena: los campos vacíos se omiten.
"""
import csv, datetime, json, math, os, re, shutil, sys
from collections import Counter, defaultdict
from pathlib import Path
import duckdb
sys.path.insert(0, str(Path(__file__).parent))
from names import show
from texts import FIELDS, key, tidy
from regulators import regulator
from places import place
from draw_rights import banned_sources, host_of

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "web" / "data"
con = duckdb.connect(str(ROOT / "data/db/lottery_atlas.duckdb"), read_only=True)

def clean(v):
    if v is None or v == "": return None
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v): return None
        if v == int(v) and abs(v) < 1e15: return int(v)
        return float(f"{v:.8g}") if abs(v) < 1e7 else round(v, 2)
    return v

def rows(sql, drop=()):
    cur = con.execute(sql); cols = [d[0] for d in cur.description]
    return [{k: c for k, v in zip(cols, r) if k not in drop and (c := clean(v)) is not None} for r in cur.fetchall()]

def group(rs, key):
    g = defaultdict(list)
    for r in rs:
        if key in r: g[r[key]].append(r)
    return g

# ---------- idiomas: cada JSON se escribe dos veces, data/es y data/en, con los mismos datos
I18N = ROOT / "web/tools/i18n"
ES = {f: json.loads((I18N / f).read_text(encoding="utf-8")) if (I18N / f).exists() else {} for f in ("es.json", "es_fixes.json")}
ES = {**ES["es.json"], **ES["es_fixes.json"]}; missing = set()
PLAIN = json.loads((I18N / "plain.json").read_text(encoding="utf-8"))   # {clave: [es, en]}: textos técnicos contados en llano
LEAD = {"Sorteo", "Sorteos", "Formato", "Original", "Era", "Régimen", "Reglas", "Expanded", "Classic", "Daily", "Physical", "Continuous", "Matrix", "Format", "Fórmula", "Changed", "From", "The", "Standard", "Current", "De", "Juego", "Actual"}
PAIR = re.compile(r"(?<![\d/.,])([^\W\d_][\w'’.-]*\s+)?(?<!\d)(\d{1,2})/(\d{2})(?:\s*\+\s*(\d)/(\d{1,2}))?(?![\d/%])")
def of(es):          # «6/49» suelto pasa a «6 de 49»; se respeta en nombres propios (Lotto 6/49), fechas y ejercicios (2019/20)
    d, y = ("de", "y") if es else ("of", "and")
    def go(m):
        w, a, b = (m[1] or "").strip(), int(m[2]), int(m[3])
        if a >= b or (w and w[0].isupper() and w not in LEAD): return m[0]
        if b < 20 and not m[4] and w.lower() not in ("fórmula", "format"): return m[0]
        return f"{m[1] or ''}{a} {d} {b}" + (f" {y} {m[4]} {d} {m[5]}" if m[4] else "")
    return go
def plain(s, es):
    s = re.sub(r"\s*(?:→|->|=>)\s*(?=\d+/\d|Gener|Trusted|Software|Certified|RNG|Digital)", ", luego " if es else ", then ", s)
    s = re.sub(r"\s*(?:→|->|=>)\s*", "; ", s)
    if es:
        s = re.sub(r"[Ee]specificación canónica de la matriz (?=\d)", "Reglas de la fórmula ", s)
        s = re.sub(r"[Ee]specificación canónica de la matriz", "Reglas", s)
        s = re.sub(r"\b((?:juegos?|lottos?|loter[ií]as?)(?: \w+)?) de matriz\b(?! \d)", r"\1 de números", s)
        s = re.sub(r"\b(M|m)atriz\b", lambda m: "Fórmula" if m[1] == "M" else "fórmula", s)
        s = re.sub(r"\b(M|m)atrices\b", lambda m: "Fórmulas" if m[1] == "M" else "fórmulas", s)
    else:
        s = re.sub(r"\bCanonical (.{0,60}?)\s*matrix specification", r"Rules of \1", s)
        s = re.sub(r"\bmatrix (games?|lotter(?:y|ies)|lottos?|draws?)\b", r"number \1", s)
        s = re.sub(r"\b(M|m)atrix\b(?! printer)", lambda m: "Format" if m[1] == "M" else "format", s)
        s = re.sub(r"\b(M|m)atrices\b", lambda m: "Formats" if m[1] == "M" else "formats", s)
    for a, b in SIMPLE["es" if es else "en"]:
        s = re.sub(a, (lambda m, b=b: b[0].upper() + b[1:] if m[0][:1].isupper() and b[:1].isalpha() else b) if "\\" not in b else b, s)
    return PAIR.sub(of(es), s)
# palabras de archivo o de estadística que nadie usa al hablar
SIMPLE = {"es": [
    (r"\s*\((?:[^()]*; )?(?:empíricamente: )?(?:primera|última) bola mayor de \d+[^()]*\)", ""),
    (r"[;,] (?:primera|última) bola mayor de \d+ (?:registrada|verificada) empíricamente el \d+ de \w+ de \d{4}", ""),
    (r"[;,]? ?\(?verificad[oa]s? empíricamente(?: en el archivo de [A-Z]\w+)?\)?", ""), (r"(comprobad|documentad|registrad|confirmad)([oa]s?) empíricamente", r"\1\2"), (r"\bempíricamente\b", "de verdad"),
    (r"\b([Aa]nálisis|[Ee]studios) empíricos\b", r"\1"), (r"\s*\(régimen legal\)", ""), (r"regímenes (?:exactos )?de fórmula", "versiones de las reglas"),
    (r"\b[Rr]égimen\b(?! (?:fiscal|legal|de |del |local|regul|general|exento|libre|imposit|tribut|jurídic|colonial|comunista|político))", "formato"),
    (r"\b[Rr]egímenes\b(?! (?:exentos|libres|fiscal|de ))", "formatos"),
    (r"[Gg]enerador criptográfico", "generador"), (r"\s*\((?:S-J-PRD-S2S-TD1 / )?RNG1/RNG2/RNG3\)", ""), (r"\s*\(registrado como RNG[^)]*\)", ""),
    (r"\b[Ss]orteo( diario)? mutuo\b", r"Sorteo\1"), (r"\bLotto mutuo\b", "Lotto"), (r"(Lotería nacional) mutua\b", r"\1"), (r"\bpremios mutuos\b", "los premios se reparten entre quienes aciertan"),
    (r"\bfondos mutuos\b", "fondos de premios"), (r"\bloterías mutuas\b", "loterías en las que se reparte el premio"), (r"\breparto mutuo\b", "reparto"), (r"\bcuota fija\b", "premio fijo"),
    (r"\bhomófono de\b", "palabra que suena como"), (r"\btransnacional\b", "internacional"), (r"\b[Aa]uditorías forenses\b", "revisiones"), (r"\b[Aa]uditoría forense\b", "revisión"),
    (r"(?<![(—] )(?<![(])\bde MUSL\b(?! \()", "de la asociación MUSL"), (r"(?<=, )(?=MUSL\b [a-zñ])", "la asociación "), (r"(?:^|(?<=\. ))MUSL\b(?= [a-zñ])", "La asociación MUSL"), (r"\bdentro de gr_national_2024\b", "dentro de las cuentas de Grecia")],
  "en": [
    (r"\s*\((?:[^()]*; )?(?:empirically[^()]*|[^()]*(?:first|last) >\d+ ball[^()]*)\)", ""), (r"\bempirically (verified|confirmed|observed|documented)\b", r"\1"), (r",? verified empirically", ""), (r"\bempirically\b", "in practice"), (r"\bempirical (stud|analys)", r"\1"),
    (r"\b(?:format|rule) regimes?\b", "rule versions"), (r"(?<!tax )(?<!legal )(?<!regulatory )(?<!statutory )(?<!free )\b[Rr]egime\b(?! of)", "format"), (r"(?<!tax )(?<!legal )(?<!regulatory )(?<!free )\b[Rr]egimes\b", "formats"),
    (r"\b[Cc]ryptographic (RNG|random)", r"\1"), (r"\s*\((?:S-J-PRD-S2S-TD1 / )?RNG1/RNG2/RNG3\)", ""), (r"\bfixed-odds\b", "fixed-prize"), (r"\bhomophone (?:of|for)\b", "word that sounds like"), (r"\btransnational\b", "international"), (r"\bformats format\b", "formats"),
    # nombres internos de columnas y tablas
    (r"[;,]? ?(?:tagged |preserved |stored |recorded )?in (?:extra_label|bonus_numbers|main_numbers)\b", ""), (r"\bbonus_numbers tracks ", ""), (r"\bwithin gr_national_2024\b", "within Greece's figures"), (r"; reconciled with tw_nta_2024\.pdf and operator_financials", "")]}
class Tx(str): es = None          # texto en inglés que lleva consigo su traducción
def tx(s):
    s = tidy(s)
    if not s: return None
    if key(s) in PLAIN: x = Tx(PLAIN[key(s)][1]); x.es = PLAIN[key(s)][0]; return x
    es = ES.get(key(s)); x = Tx(plain(s, False)); x.es = plain(es, True) if es else None
    if x.es is None and re.search(r"[A-Za-z]{3}", s): missing.add(s)
    return x
def ours(s, es):     # la base firma como «Lottery Atlas»; la web habla de «este archivo»
    if not isinstance(s, str) or "Lottery Atlas" not in s: return s
    s = re.sub(r"(^|[.!?]\s+)Lottery Atlas", lambda m: m.group(1) + ("Este archivo" if es else "This archive"), s)
    return s.replace("Lottery Atlas", "este archivo" if es else "this archive")
def lang(o, es):
    if isinstance(o, dict): return {k: lang(v, es) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [lang(v, es) for v in o]
    return ours((o.es or str(o)) if es and isinstance(o, Tx) else o, es)
def dump(path, obj):
    for l in ("es", "en"):
        p = OUT / l / path; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(lang(obj, l == "es"), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
# notas que solo repiten lo que ya dice la ficha
NOTHING = re.compile(r"(Regular member of The European|WLA Regular|Authorized national lottery|Official national lottery operator in|State-administered lottery of)")
def translate(rs, table):
    for r in rs:
        if r.get("regulator_name"): x = Tx(r["regulator_name"]); x.es = regulator(str(x)); r["regulator_name"] = x
        if r.get("winner_location"): x = Tx(re.sub(r"\s*\((?:HUF|PLN|NOK|DKK|HRK|€)[^)]*\)", "", r["winner_location"])); x.es = place(str(x)); r["winner_location"] = x
        if "National Aggregate" in str(r.get("operator_name", "")): x = Tx("All US state lotteries together"); x.es = "Todas las loterías estatales de Estados Unidos juntas"; r["operator_name"] = x
        if NOTHING.match(str(r.get("beneficiary_notes", ""))): r.pop("beneficiary_notes")
        if table == "prize_tiers" and not r.get("match_rule") and r.get("tier_name"): r["match_rule"] = r["tier_name"]
        for f in FIELDS.get(table, ()):
            if f in r:
                v = tx(r.pop(f))
                if v: r[f] = v
        if table == "prize_tiers" and not r.get("match_rule") and r.get("tier_name"): r["match_rule"] = tx(r["tier_name"])   # la regla era solo una nota interna
    return rs

shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(parents=True)

countries = translate(rows("select * from countries order by country_name_en"), "countries")
T = {t: translate(rows(f"select * from {t} {o}"), t) for t, o in {
    "operators": "order by annual_sales_usd desc nulls last",
    "operator_financials": "where not coalesce(is_aggregate_entity,false) order by operator_id, fiscal_year",
    "historical_timeline": "order by year, exact_date",
    "state_fiscal_capture": "order by iso2, fiscal_year",
    "game_profitability_economics": "order by annual_sales_usd desc nulls last",
    "draw_hardware_and_rng": "", "participation_and_demographics": "",
    "ticket_price_history": "order by effective_year",
    "famous_cases_dossier": "order by year",
    "lottery_regulation_and_governance": "order by jurisdiction_level, jurisdiction_name",
    "unclaimed_prizes_and_payout_rules": "order by amount_usd desc nulls last",
    "charity_and_postcode_lotteries": "", "macro_shock_longitudinal_panel": "order by iso2, fiscal_year",
    "prize_tiers": "order by game_id, tier_rank",
    "jackpot_records": "order by advertised_jackpot_usd desc nulls last",
    "civic_projects_funded": "", "cultural_traditions_catalog": "",
    "archival_media_manifest": "", "game_rule_regimes": "order by game_id, regime_id",
    "macro_indicators_ppp": "", "v_country_economics": ""}.items()}

games = rows("""select g.*, v.n_primary_draws n_draws, v.first_draw_date, v.last_draw_date
  from games g left join v_game_coverage v using(game_id) order by v.n_primary_draws desc nulls last""")
translate(games, "games")
for g in games:                 # own: el número extra se elige aparte; half: también gana quien no acierta nada; draw: el dibujo de la apuesta cuadra con la probabilidad
    k, n, m, b, o = (g.get(x) or 0 for x in ("current_main_pick_k", "current_main_pool_n", "current_bonus_pick_m", "current_bonus_pool_b", "jackpot_odds_denominator"))
    if k and n >= k and o:
        base = math.comb(n, k); near = lambda v: abs(v / o - 1) < .01
        g["bet"] = "own" if m and b and near(base * math.comb(b, m)) else "main" if near(base) else "half" if near(base / 2) else "refund" if g["game_id"] == "es_la_primitiva" else "other"
for g in games:
    n = show(g); g["name"] = Tx(n if isinstance(n, str) else n[1])
    if not isinstance(n, str): g["name"].es = n[0]
    o = re.sub(r"\s*\([^)]*\)", "", g.get("native_name", "")).strip()
    if re.search(r"[^\u0000-\u024f\u1e00-\u1eff\u2000-\u206f]", o): g["script"] = o        # nombre en su alfabeto
# aciertos de cada premio, para dibujarlos: hit = [bolas, extras]
for p in T["prize_tiers"]:
    r = p.get("match_rule", ""); m = re.match(r"^(?:Match )?(\d+)(?: of \d+| main| numbers| \+ Bonus$| \(Jackpot\)$|$)", r)
    if m and " OR " not in r and "digit" not in r:
        b = r.split("+", 1)[1] if "+" in r else ""; d = re.search(r"\d+", re.sub(r"\([^)]*\)", "", b)); p["hit"] = [int(m[1]), 0 if not b else int(d[0]) if d and int(d[0]) < 4 else 1]

# ---------- imágenes: rutas locales si fetch_media.py ya las descargó
media_dir = ROOT / "web" / "media"
DATES = json.loads((ROOT / "web/tools/media_dates.json").read_text(encoding="utf-8"))   # fecha de lo que se ve, no de la subida
for m in T["archival_media_manifest"]:
    i = m["media_id"]; f = media_dir / "full" / f"{i}.webp"
    th = (m.pop("thumb_url", None) or m.get("image_url", "")).split("?")[0]
    if i == "media_at_1876_friedlaender_nach_der_lotterieziehung": m["description"] = tx(m["description"].replace("1876 painting", "painting"))   # Commons lo fecha en 1859
    m.pop("image_url", None); y = str(m.pop("year_created", "") or "")
    if i in DATES: m["when"] = y if DATES[i] == "=" else DATES[i]
    elif y: m["photo"] = y
    if f.exists(): m["local"] = f"media/full/{f.name}"; m["small"] = f"media/small/{f.name}"
    else: m["image_url"] = th

by_iso = {t: group(rs, "iso2") for t, rs in T.items()}
games_iso = group(games, "iso2")
econ = {r["iso2"]: r for r in T["v_country_economics"]}

shared = defaultdict(list)      # operadores supranacionales -> países que participan
for o in T["operators"]:
    parts = [p.strip() for p in str(o.get("participating_iso2", "")).replace("|", ",").split(",") if p.strip()]
    if len(parts) > 1:
        for p in parts:
            shared[p] += [g["game_id"] for g in games if g.get("operator_id") == o["operator_id"] and g["iso2"] != p]

SLIM = ["bet", "game_id", "name", "script", "game_name", "native_name", "iso2", "mechanic_family", "launch_year", "status", "is_national_flagship",
        "current_main_pick_k", "current_main_pool_n", "current_bonus_pick_m", "current_bonus_pool_b",
        "jackpot_odds_denominator", "nominal_rtp_pct", "ticket_price_usd", "n_draws", "first_draw_date", "last_draw_date", "draw_frequency"]
slim = lambda g: {k: g[k] for k in SLIM if k in g}

reg = {}
for r in T["lottery_regulation_and_governance"]:
    if r.get("jurisdiction_level") == "national": reg.setdefault(r["iso2"], r)
part = {r["iso2"]: r for r in T["participation_and_demographics"]}
G = {g["game_id"]: g for g in games}
work = {}                       # minutos de trabajo por boleto, último precio: primero el juego insignia
for p in T["ticket_price_history"]:
    if p.get("est_wage_minutes_to_buy") and p.get("effective_year", 0) >= 2015 and p["game_id"] in G:
        k = (bool(G[p["game_id"]].get("is_national_flagship")), p["effective_year"], G[p["game_id"]].get("n_draws", 0))
        if p["iso2"] not in work or k > work[p["iso2"]][0]: work[p["iso2"]] = (k, p)
world = []
for c in countries:
    i = c["iso2"]; e = econ.get(i, {})
    row = {"id": i, "iso3": c.get("iso3"), "en": c["country_name_en"], "es": c.get("country_name_es"), "region": c.get("region"), "type": c.get("entity_type"),
           "status": c.get("has_national_lottery"), "first": c.get("first_recorded_lottery_year"), "modern": c.get("modern_national_lottery_year"),
           "tax": c.get("tax_rate_top_pct") if c.get("tax_regime_type") != "not_applicable" else None,
           "pop": c.get("population"), "sales": e.get("total_sales_usd"), "spc": e.get("sales_per_capita_usd"),
           "rtp": e.get("weighted_rtp_pct"), "basis": e.get("accounting_basis"), "fy": e.get("fiscal_year"),
           "games": len(games_iso.get(i, [])), "draws": sum(g.get("n_draws", 0) for g in games_iso.get(i, [])),
           "age": reg.get(i, {}).get("min_legal_age"), "anon": reg.get(i, {}).get("winner_anonymity_rule"), "online": reg.get(i, {}).get("online_lottery_legality"), "claim": reg.get(i, {}).get("claim_deadline_days"),
           "play": part.get(i, {}).get("adult_participation_annual_pct"), "pick": part.get(i, {}).get("quick_pick_share_pct"),
           "mins": work[i][1]["est_wage_minutes_to_buy"] if i in work else None, "minsg": work[i][1]["game_id"] if i in work else None, "minsy": work[i][1]["effective_year"] if i in work else None,
           "model": c.get("state_monopoly_model"), "sub": c.get("subregion"), "gdp": e.get("sales_pct_gdp"), "blend": e.get("includes_blended_casino_sports") or None,
           "ads": reg.get(i, {}).get("advertising_restriction_level"), "ident": reg.get(i, {}).get("mandatory_player_id_or_limits"),
           "week": part.get(i, {}).get("weekly_regular_players_pct"), "net": part.get(i, {}).get("online_digital_sales_share_pct"), "pos": part.get(i, {}).get("retail_pos_per_100k_adults"),
           "suits": part.get(i, {}).get("suits_regressivity_index"),
           "media": len(by_iso["archival_media_manifest"].get(i, []))}
    world.append({k: v for k, v in row.items() if v is not None})
    d = {"country": c, "econ": e, "games": [slim(g) for g in games_iso.get(i, [])],
         "shared": [slim(g) for g in games if g["game_id"] in set(shared.get(i, []))]}
    for t in by_iso:
        if t in ("v_country_economics", "prize_tiers", "game_rule_regimes", "ticket_price_history", "draw_hardware_and_rng"): continue
        if by_iso[t].get(i): d[t] = by_iso[t][i]
    dump(f"c/{i}.json", d)

# ---------- los 3 M de sorteos, un TSV por juego: fecha, números, extra, billete, sesión, bote, moneda, acertantes, fondo de premios, orden de salida
(OUT / "d").mkdir()
# Fuentes que prohíben por escrito republicar sus resultados: su lista de sorteos no sale en la web publicada
# (sí las cuentas hechas con ella). Con --full se exporta todo, solo para uso local.
BANNED = set() if "--full" in sys.argv else banned_sources()
held = Counter(); newest = {}
def nums(s):
    return "" if not s else s.strip("[]").replace(",", " ").replace('"', "")
total = 0; peak = defaultdict(dict)      # bote más alto de cada año, por moneda
for g in games:
    if not g.get("n_draws"): continue
    cur = con.execute("""select draw_date, main_numbers, bonus_numbers, ticket_number_str, extra_label, jackpot_local, jackpot_currency, jackpot_winners, total_prize_pool_local, main_numbers_drawn_order, source_id, supplemental_source_ids
        from draws where game_id=? and is_primary_record order by draw_date desc, draw_id""", [g["game_id"]])
    with open(OUT / "d" / f"{g['game_id']}.tsv", "w", encoding="utf-8") as f:
        for dt, m, b, t, x, j, jc, w, pool, order, src, sup in cur.fetchall():
            if sup:      # un dato suelto (el bote, los acertantes) que viene de una fuente que lo prohíbe tampoco se publica
                no = {k for k, s in json.loads(sup).items() if s in BANNED}
                if "bonus_numbers" in no: b = None
                if "ticket_number_str" in no: t = None
                if "jackpot_local" in no or "jackpot_currency" in no: j = jc = None
                if "jackpot_winners" in no: w = None
                if "total_prize_pool_local" in no: pool = None
                if "main_numbers_drawn_order" in no: order = None
            lab = ""
            if x:
                try:
                    o = json.loads(x); lab = str(o.get("wheel_name") or o.get("session") or "")
                    if o.get("draw_time"): lab += " " + str(o["draw_time"])
                    if o.get("sold_in"): lab = str(o["sold_in"]).replace("( ", "(").replace(" )", ")").replace(" ,", ",").replace("\u200b", "")
                    if o.get("sold_in"): lab = re.sub(r"\s*\[ ?\w+ ?\]", "", lab)
                except Exception: lab = ""
            o = nums(order) if order and order != m else ""; o = o if len(o.split()) <= 10 and sorted(o.split(), key=int) == sorted(nums(m).split(), key=int) else ""
            if j and jc: k = (jc, int(dt[:4])); peak[g["game_id"]][k] = max(peak[g["game_id"]].get(k, 0), j)
            line = "\t".join([dt or "", nums(m), nums(b), t or "", " ".join(lab.split()), "" if j is None else f"{j:.0f}", jc or "", "" if w is None else f"{w:.0f}", "" if pool is None else f"{pool:.0f}", o]).rstrip("\t"); total += 1
            newest.setdefault(g["game_id"], line)
            if src in BANNED: held[g["game_id"]] += 1
            else: f.write(line + "\n")
    if held[g["game_id"]] == g["n_draws"]: os.remove(f.name)

# ---------- juegos
bg = {t: group(T[t], "game_id") for t in ("prize_tiers", "game_rule_regimes", "ticket_price_history", "draw_hardware_and_rng",
      "game_profitability_economics", "jackpot_records", "historical_timeline", "famous_cases_dossier", "archival_media_manifest", "unclaimed_prizes_and_payout_rules")}
trad = group(T["cultural_traditions_catalog"], "related_game_id")
stats = group(rows("select * from draw_statistics order by first_draw_date"), "game_id")
term = group(rows("select * from terminaciones_statistics order by ending_digit"), "game_id")
freq = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
for g, r, bt, v, o, e, z in con.execute("select game_id,regime_id,ball_type,ball_value,observed_count,expected_count,z_score from ball_frequencies order by 1,2,3,4").fetchall():
    freq[g][r][bt].append([v, o, clean(e), None if z is None else round(z, 2)])
def cur(name): return [{k: (int(float(v)) if re.fullmatch(r"-?\d+(\.0+)?", v) else float(v) if re.fullmatch(r"-?\d*\.\d+(e-?\d+)?", v) else v) for k, v in r.items() if v != ""} for r in csv.DictReader(open(ROOT / "data/curated" / name, encoding="utf-8"))]
share = {r["game_id"]: r for r in cur("lottery_gini_index.csv")}; dates = {r["game_id"]: r for r in cur("conscious_selection_by_game.csv")}
ops = {o["operator_id"]: o for o in T["operators"]}
sources = {r["source_id"]: r for r in rows("select source_id,title,url,license_or_terms,accessed_at from sources_manifest")}
gsrc = defaultdict(list)
for g, s, n in con.execute("select game_id, source_id, count(*) from draws where is_primary_record group by 1,2 order by 3 desc, 2").fetchall():
    if s in sources: gsrc[g].append({**sources[s], "n": n, "host": host_of(sources[s].get("url")).removeprefix("www."), **({"held": 1} if s in BANNED else {})})
for g in games:
    i = g["game_id"]; d = {"game": g, "operator": ops.get(g.get("operator_id"))}
    for t, m in bg.items():
        if m.get(i): d[t] = m[i]
    if trad.get(i): d["cultural_traditions_catalog"] = trad[i]
    if stats.get(i): d["stats"] = stats[i]
    if term.get(i): d["terminaciones"] = term[i]
    if i in freq: d["freq"] = freq[i]
    if i in share: d["share"] = {k: share[i][k] for k in ("overall_hit_rate_pct", "top_tier_pool_share_pct", "evidence_tier", "n_tiers") if k in share[i]}
    if i in dates and dates[i].get("spearman_p_cal_all", 1) < .05 and dates[i].get("mean_winners_all_calendar_1_31"): d["dates"] = {k: dates[i][k] for k in ("n_winning_draws", "mean_winners_all_calendar_1_31", "mean_winners_high_balls_gt31") if k in dates[i]}
    if peak.get(i):
        c = max({k[0] for k in peak[i]}, key=lambda c: sum(k[0] == c for k in peak[i])); d["peak"] = {"cur": c, "y": [[y, round(v)] for (cc, y), v in sorted(peak[i].items(), key=lambda z: z[0][1]) if cc == c]}
    if gsrc.get(i): d["draw_sources"] = gsrc[i]
    if i in newest: d["latest"] = newest[i]
    if held[i]: d["held"] = held[i]
    dump(f"g/{i}.json", d)

# ---------- salas
dump("timeline.json", T["historical_timeline"]); dump("cases.json", T["famous_cases_dossier"])
dump("traditions.json", T["cultural_traditions_catalog"]); dump("civic.json", T["civic_projects_funded"])
dump("media.json", T["archival_media_manifest"]); dump("records.json", T["jackpot_records"])
dump("unclaimed.json", T["unclaimed_prizes_and_payout_rules"]); dump("charity.json", T["charity_and_postcode_lotteries"])
dump("fiscal.json", T["state_fiscal_capture"]); dump("hardware.json", T["draw_hardware_and_rng"])
dump("panel.json", [{k: r[k] for k in ("iso2", "fiscal_year", "accounting_basis", "lottery_sales_real_2025_usd") if k in r} for r in T["macro_shock_longitudinal_panel"]])
reject = con.execute("select count(*) filter (where reject_uniform_fdr_05), count(*) from draw_statistics where reject_uniform_fdr_05 is not null").fetchone()
dump("findings.json", {"uniform": reject, "uniform_games": rows("select game_id, regime_id, n_draws from draw_statistics where reject_uniform_fdr_05 order by n_draws desc"),
    "fatigue": cur("jackpot_fatigue_panel.csv"), "decades": cur("jackpot_fatigue_by_decade.csv"), "spheres": cur("conscious_selection_by_sphere.csv"), "haircut": cur("jackpot_haircut_by_country.csv"),
    "gfc": cur("wave4_gfc_2009_recession_comparison.csv"), "covid": cur("wave4_covid_2020_shock_comparison.csv"), "products": cur("wave3_product_category_profitability.csv"),
    "afford": [{k: r[k] for k in ("game_id", "iso2", "effective_year", "ticket_price_local", "currency_code", "est_wage_minutes_to_buy") if k in r} for r in T["ticket_price_history"] if r.get("est_wage_minutes_to_buy") and r["effective_year"] >= 2024 and G[r["game_id"]].get("is_national_flagship")],
    "share": [{k: r[k] for k in ("game_id", "overall_hit_rate_pct", "top_tier_pool_share_pct") if k in r} for r in share.values() if r["evidence_tier"].startswith("exact")],
    "hardware": cur("wave3_hardware_uniformity_summary.csv"), "quick": cur("wave4_quickpick_vs_conscious_selection.csv"),
    "myths": con.execute("""select sum(n_draws), sum(n_draws*pct_draws_with_consec)/sum(n_draws), sum(n_draws*odd_frac_obs)/sum(n_draws)*100, sum(n_draws*odd_frac_theo)/sum(n_draws)*100 from draw_statistics where main_pick_k between 5 and 7 and pct_draws_with_consec is not null and main_pool_n>=30""").fetchone()})
dump("products.json", [{k: r[k] for k in ("game_id", "iso2", "game_or_category_name", "fiscal_year", "annual_sales_usd", "rtp_pct", "net_state_profit_usd") if k in r} for r in T["game_profitability_economics"] if r.get("annual_sales_usd") and not r.get("is_nested_subcomponent")])
dump("sources.json", rows("select source_id,title,url,license_or_terms,accessed_at,record_count from sources_manifest order by title"))
lit = {}
for f in ("ACADEMIC_LITERATURE.csv", "ACADEMIC_LITERATURE_W2_EXPANSION.csv"):
    for r in csv.DictReader(open(ROOT / "research" / f, encoding="utf-8")):
        lit[(r.get("doi") or r.get("title")).lower()] = {k: v for k, v in r.items() if v}
dump("literature.json", sorted(lit.values(), key=lambda r: str(r.get("year", "")), reverse=True))
dump("world.json", {"built": datetime.date.today().isoformat(), "countries": world, "games": [slim(g) for g in games], "totals": {
    "draws": total, "listed": total - sum(held.values()), "games": len(games), "countries": sum(1 for c in countries if c.get("entity_type") == "sovereign_or_territory"),
    "sources": len(sources), "events": len(T["historical_timeline"]), "cases": len(T["famous_cases_dossier"]), "media": len(T["archival_media_manifest"]),
    "first_draw": con.execute("select min(draw_date) from draws").fetchone()[0], "last_draw": con.execute("select max(draw_date) from draws").fetchone()[0]}})
if missing: print(f"{len(missing)} textos sin traducir (se muestran en inglés): ver web/README.md")
print(f"{total:,} sorteos, {len(games)} juegos, {len(countries)} países")
