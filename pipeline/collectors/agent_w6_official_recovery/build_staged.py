"""Junta lo recuperado por los colectores agent_w6_* en una sola tabla lista para la base.

Para cada sorteo decide si la fuente nueva sustituye a la que había:
- si la que había ya se puede publicar, se queda;
- si no, entra la nueva: primero la oficial, luego la que tiene licencia, luego el resto;
- si los números no coinciden y la que había es la propia lotería, no se cambia nada (el sorteo sigue retenido);
- si los números no coinciden y la que había era un recopilador, entra la nueva y queda anotado en conflicts.csv;
- un sorteo que no estaba solo se añade si no es uno repetido con otra etiqueta de sesión.

Uso: .venv/bin/python pipeline/collectors/agent_w6_official_recovery/build_staged.py [base.duckdb]
La base que se lee es la anterior a esta incorporación. Escribe data/staged/agent_w6_official_recovery/.
"""
import json, re, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import duckdb, pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.schema import SCHEMAS
from web.tools.draw_rights import banned_sources, host_of

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/backup_pre_w6/db/lottery_atlas.duckdb"
OUT = ROOT / "data/staged/agent_w6_official_recovery"
PARTS = [p for p in sorted((ROOT / "data/staged").glob("agent_w6_*")) if p != OUT and (p / "draws.parquet").exists()]
# webs que no son la lotería ni un organismo público
THIRD = ("lotteryextreme", "lotterypredictor", "lotteryinformation", "lotterycritic", "lottodatabase", "-digit-lottery", "lottery-winners-numbers",
         "draw-data", "tirage-euromillions", "github", "huggingface", "4dlivetoday", "24lottos", "africanlottery", "wikipedia")
COMPILERS = ("lotterycorner", "lottolyzer", "lotteryguru", "lottery.co.uk", "irishlottery", "lottery.net", "za.national-lottery.com", "thekyo.jp", "loto-life",
             "magayo", "4dmoon", "loteriadela1", "lotterytexts", "decimosdeloterias")

# el PDF oficial de Florida no dice qué sorteo es de mediodía y cuál de noche; al leerlo se cruzaron los que caían en un cambio de página
SESSION_FIXED = {"us_fl_fantasy_5"}

# filas de recopilador que se han comprobado erróneas y no entran
BAD = [
    ("us_mn_gopher_5", "w6_lp_", "2005-09-23"),      # mezcla la bola extra con las cinco y pierde la más alta (contrastado con lottery.state.mn.us/g5_d365.html)
    ("ch_swiss_lotto", "w6_r2_ch_damoiser", "1980"),  # 1979 mal leído en origen: ceros, repetidos y complementarios de tres cifras
]
# lotterypredictor.com recorta la bola extra a su primera cifra (25 sale como 2): sirven las bolas principales, la extra no
CUT_BONUS = {"us_ky_cash_ball", "us_md_bonus_match_5"}
# reglas anteriores a las que ya estaban en la base: cambian justo cuando los sorteos empiezan (o dejan) de pasar de un número
SEEN = "Matrix read from the draws themselves: {} is the highest number in every draw of the period."
RULES = [  # game_id, regime_id, desde, hasta, k, n (y cuántas bolas extra del mismo bombo, si las hay; negativo si salen de un bombo propio del mismo tamaño)
    ("ua_super_loto", "r00a", "2001-04-01", "2003-12-30", 6, 45), ("ua_super_loto", "r00b", "2003-12-31", "2005-12-23", 6, 49),
    ("ua_super_loto", "r00c", "2005-12-24", "2008-11-05", 6, 54), ("ua_super_loto", "r01", "2008-11-06", "", 6, 52),
    ("lk_ada_kotipathi", "r00", "2021-04-01", "2023-07-03", 4, 77), ("lk_ada_kotipathi", "r01", "2023-07-04", "", 4, 76),
    ("lk_jayoda", "r00", "2021-04-05", "2023-06-26", 4, 70), ("lk_jayoda", "r01", "2023-06-27", "", 4, 68),
    ("lk_super_ball", "r00", "2021-04-01", "2025-02-20", 4, 77), ("lk_super_ball", "r01", "2025-02-21", "", 4, 80),
    ("us_or_megabucks", "r00", "1989-11-01", "1990-01-05", 6, 42), ("us_or_megabucks", "r01", "1990-01-06", "2001-06-04", 6, 44),
    ("co_baloto_revancha", "r00", "2012-10-20", "2017-04-19", 6, 45), ("co_baloto_revancha", "r01", "2017-04-20", "", 5, 43),
    ("us_mn_gopher_5", "r00", "2005-08-30", "2005-09-22", 5, 42), ("us_mn_gopher_5", "r01", "2005-09-23", "", 5, 47),
    ("us_sc_palmetto_cash_5", "r00", "2002-06-21", "2005-02-13", 5, 36), ("us_sc_palmetto_cash_5", "r01", "2005-02-14", "2024-03-17", 5, 38),
    ("uy_5_de_oro", "r02", "1998-01-01", "2014-03-18", 5, 44), ("uy_5_de_oro", "r03", "2014-03-19", "", 5, 48),
    ("do_leidsa_loto_mas", "r01", "1997-11-01", "2024-02-09", 6, 38), ("do_leidsa_loto_mas", "r02", "2024-02-10", "", 6, 40),
    ("us_fl_fantasy_5", "r00", "1989-05-02", "1993-04-27", 5, 39), ("us_fl_fantasy_5", "r01", "1993-04-28", "2001-07-15", 5, 26),
    ("ca_lottario", "r00", "1978-11-18", "1992-01-31", 6, 39, True), ("ca_lottario", "r01", "1992-02-01", "", 6, 45),
    ("ca_ontario_encore", "r00", "2001-05-29", "2004-10-05", 6, 9), ("ca_ontario_encore", "r01", "2004-10-06", "", 7, 9),
    *((g, *x) for g, a in (("pr_loto_cash", "1991-07-19"), ("pr_revancha_x2", "2002-10-02")) for x in (
        *([("r00a", a, "1997-10-02", 6, 38)] if a < "1997" else []), ("r00b", max(a, "1997-10-03"), "2008-10-21", 6, 42),
        ("r00c", "2008-10-22", "2015-12-31", 6, 46), ("r01", "2016-01-01", "2021-05-14", 5, 40))),
    ("us_ny_lotto", "r00a", "1998-03-07", "1999-02-23", 6, 54, True), ("us_ny_lotto", "r00b", "1999-02-24", "2001-09-11", 6, 51, True),
    ("cz_sportka", "r00", "1957-04-28", "1976-12-31", 6, 49), ("cz_sportka", "r01", "1977-01-01", "", 6, 49),
    ("is_lotto", "r00", "1986-11-29", "1988-09-09", 5, 32), ("is_lotto", "r01", "1988-09-10", "2008-06-28", 5, 38),
    ("hr_loto_7", "r00", "1991-10-15", "1994-12-31", 7, 39), ("hr_loto_7", "r01", "1995-01-01", "2018-10-10", 7, 39),
    ("hr_loto_6", "r00", "1988-11-06", "1995-03-11", 6, 45), ("hr_loto_6", "r01", "1995-03-12", "", 6, 45),
    ("ru_gosloto_5_36", "r00", "2009-11-06", "2017-09-18", 5, 36), ("ru_gosloto_5_36", "r01", "2017-09-19", "", 5, 36),
    ("au_saturday_lotto", "r01", "1972-06-22", "1985-07-05", 6, 40, 1), ("au_saturday_lotto", "r02", "1985-07-06", "", 6, 45, 2),
    ("th_glo_lottery", "r00", "1990-10-16", "1995-01-15", 7, 9), ("th_glo_lottery", "r01", "1995-01-16", "2015-08-31", 6, 9),
    ("pe_la_tinka", "r01", "1994-10-16", "1997-09-06", 6, 36), ("pe_la_tinka", "r01b", "1997-09-07", "1998-02-07", 6, 39),
    ("pe_la_tinka", "r01c", "1998-02-08", "1999-06-26", 6, 43), ("pe_la_tinka", "r01d", "1999-06-27", "2000-07-08", 6, 43, 1), ("pe_la_tinka", "r02", "2000-07-09", "2022-02-16", 6, 45, 1),
    ("jm_svl_lotto", "r00a", "2004-03-31", "2014-08-29", 6, 37, 1), ("jm_svl_lotto", "r00b", "2014-08-30", "2015-08-25", 6, 39, 1), ("jm_svl_lotto", "r01", "2015-08-26", "", 6, 38, 1),
    *(x for g in ("bb_super_lotto", "kn_super_lotto", "sx_super_lotto") for x in ((g, "r00", "2009-08-25", "2010-12-13", 5, 35, -1), (g, "r01", "2010-12-14", "", 5, 35, 1))),
    ("us_id_weekly_grand", "r01", "2011-08-20", "2024-06-22", 5, 32),
]


# estrenos que el catálogo tenía mal y que el primer sorteo del archivo de la propia lotería corrige
LAUNCH = {"il_777": "2002-03-13", "ua_loto_maxima": "2008-12-09", "hr_sve_ili_nista": "2022-05-17", "tw_3_star": "2005-12-19",
          "pr_pega_4": "2002-07-10"}


def salvador_dates(old):
    """En la base, la Lotra de El Salvador lleva la fecha «cobrados desde» de la lista oficial, un día después del sorteo. Devuelve las filas con la fecha y el número de la lista."""
    months = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}
    lists = {}
    for x in json.loads((ROOT / "data/raw/agent_w6_hist_america/sv_lnb/sv_lnb_parsed.json").read_text()):
        t = x.get("text_head") or ""
        days = [f"{y}-{months[m.lower()]:02d}-{int(d):02d}" for d, m, y in re.findall(r"(\d{1,2})\s+de\s+([a-z]+)\s+(?:de\s+|del\s+)?(\d{4})", t, re.I) if m.lower() in months]
        n = re.search(r"Sorteo\s+[^\n]*?No\.?\s*(\d{1,4})", t, re.I)
        if days:
            lists[min(days)] = (n[1] if n else "", t)
    fixed = []
    for did, g, d, *_ in list(old.values()):
        if g != "sv_lotra":
            continue
        day = str(date.fromisoformat(str(d)[:10]) - timedelta(1))
        ticket = old[did][5]
        n, t = lists[day]
        assert re.search(rf"\b{ticket}\b|{ticket[1:]}\s+\$", t), (did, day)      # el billete premiado está en la lista de ese día
        fixed.append((did, {"draw_id": f"sv_lotra_{day}_{n or 1}", "draw_date": day, "draw_year": int(day[:4]), "draw_number": n}))
    return fixed


def no_echoes(df, old, digits):
    """Quita los sorteos nuevos que solo repiten el de uno a tres días antes: webs que enseñan el último resultado los días sin sorteo."""
    seen = defaultdict(set)
    for r in old.values():
        seen[r[1], tuple(sorted(nums(r[3])))].add(str(r[2])[:10])
    for g, m, d in zip(df.game_id, df.main_numbers, df.draw_date):
        seen[g, tuple(sorted(nums(m)))].add(d)
    busy = {g for g, x in df.groupby("game_id") if len(x) > 1.5 * x.draw_date.nunique()}   # con decenas de sorteos al día, repetir combinación es normal
    echo = []
    for i, did, g, m, d in zip(df.index, df.draw_id, df.game_id, df.main_numbers, df.draw_date):
        k = tuple(sorted(nums(m)))
        if did in old or g in digits or g in busy or len(k) < 5:
            continue
        day = date.fromisoformat(d)
        if any(str(day - timedelta(x)) in seen[g, k] for x in (1, 2, 3)):
            echo.append(i)
    print("ecos del sorteo anterior, fuera:", df.loc[echo].groupby("game_id").size().to_dict())
    return df.drop(index=echo)


def rules_and_years(con, df):
    """Alarga hacia atrás las reglas y el año de estreno cuando hay sorteos anteriores, y aparta las filas que no caben en su regla."""
    reg = con.execute("select regime_id,game_id,effective_from,effective_to,main_pick_k,main_min_val,main_max_val,bonus_pick_m,bonus_min_val,bonus_max_val from game_rule_regimes").df()
    fam = con.execute("select game_id,mechanic_family,launch_year from games").df().set_index("game_id")
    out = []
    for g, rid, a, b, k, n, *extra in RULES:
        i = reg.regime_id == f"{g}_{rid}"
        dig = fam.mechanic_family.get(g) in ("digits_draw", "passive_raffle_ticket")
        note = "" if i.any() else f"{k} digits in this period, as seen in every draw." if dig else SEEN.format(n)
        m, lo, own = abs(sum(extra)), int(not dig), sum(extra) < 0
        if i.any():
            reg.loc[i, ["effective_from", "effective_to"]] = [a, b]
        else:
            cur = con.execute("select currency_code from game_rule_regimes where game_id=? limit 1", [g]).fetchone()[0]
            reg.loc[len(reg)] = [f"{g}_{rid}", g, a, b, k, lo, n, m, 1 if m else None, n if m else None]
        out.append({"regime_id": f"{g}_{rid}", "game_id": g, "effective_from": a, "effective_to": b, "change_notes": note,
                    **({"bonus_pick_m": m} if i.any() and m else {} if i.any() else {"main_pick_k": k, "main_pool_n": n + dig, "main_min_val": lo, "main_max_val": n, "bonus_pick_m": m, "bonus_pool_b": n * m, "bonus_min_val": m or None, "bonus_max_val": n if m else None, "bonus_from_same_pool": bool(m) and not own, "currency_code": cur})})
    drop, longer, years, nobonus = set(), [], [], {}
    for g, x in df.groupby("game_id"):
        rs = reg[reg.game_id == g].sort_values("effective_from")
        first = str(rs.effective_from.iloc[0] or "") if len(rs) else ""
        lo = x.draw_date.min()
        if first and lo < first:
            top = max((max(nums(m), default=0) for m, d in zip(x.main_numbers, x.draw_date) if d < first), default=0)
            kn = sum(len(nums(m)) for m, d in zip(x.main_numbers, x.draw_date) if d < first)
            pool = float(rs.main_max_val.iloc[0]) if pd.notna(rs.main_max_val.iloc[0]) else 0
            chance = (top / pool) ** kn if pool and fam.mechanic_family.get(g) != "digits_draw" else 1      # ¿es normal no haber visto los más altos?
            longer.append((g, first, lo, top, pool, "OJO: quizá otra fórmula" if chance < .01 else ""))
            reg.loc[rs.index[0], "effective_from"] = lo
            out.append({"regime_id": rs.regime_id.iloc[0], "game_id": g, "effective_from": lo, "effective_to": rs.effective_to.iloc[0]})
            rs = reg[reg.game_id == g].sort_values("effective_from")
        ly = fam.launch_year.get(g)
        if pd.notna(ly) and int(lo[:4]) < int(ly):
            years.append({"game_id": g, "launch_year": lo[:4]})
        rl = [tuple(r) for r in rs[["effective_from", "effective_to", "main_min_val", "main_max_val", "bonus_min_val", "bonus_max_val", "bonus_pick_m"]].itertuples(index=False)]
        lacking = defaultdict(lambda: [0, []])      # filas sueltas sin su bola extra en una época en la que casi todas la traen: incompletas
        for i, d, m, b in zip(x.index, x.draw_date, x.main_numbers, x.bonus_numbers):
            m, b = nums(m), nums(b)
            r = next((r for r in rl if (r[0] or "") <= d <= (r[1] or "9999")), None)
            bad = r is None and rl
            if r and m and pd.notna(r[6]) and r[6] > 0:
                lacking[r][0] += 1
                if not b:
                    lacking[r][1].append(i)
            if r and m and pd.notna(r[3]):
                bad = min(m) < r[2] or max(m) > r[3]
            if r and b and pd.notna(r[5]):
                bad = bad or min(b) < r[4] or max(b) > r[5]
            if fam.mechanic_family.get(g) not in ("digits_draw", "passive_raffle_ticket") and g != "mx_gana_gato":
                bad = bad or len(set(m)) < len(m)
            if bad:
                drop.add(i)
        for n, ii in lacking.values():
            if len(ii) < .02 * n:
                drop.update(ii)
                nobonus.update({g: len(ii)} if ii else {})
    for g, day in LAUNCH.items():
        years = [y for y in years if y["game_id"] != g] + [{"game_id": g, "launch_year": day[:4]}]
        first = reg[reg.game_id == g].sort_values("effective_from").iloc[0]
        if str(first.effective_from or "") < day:
            out.append({"regime_id": first.regime_id, "game_id": g, "effective_from": day, "effective_to": first.effective_to})
    print("sin su bola extra, fuera:", nobonus)
    print("reglas alargadas (juego, antes, ahora, mayor número visto, máximo de la regla):", *longer, sep="\n  ")
    print("no caben en su regla:", df.loc[sorted(drop)].groupby(["game_id", "source_id"]).size().to_dict())
    return df.drop(index=drop), pd.DataFrame(out), pd.DataFrame(years)


@lru_cache(None)
def nums(v):
    return tuple(int(x) for x in re.findall(r"\d+", "" if v is None or v != v else str(v)))


def main():
    con = duckdb.connect(str(BASE), read_only=True)
    banned = banned_sources()
    url = dict(con.execute("select source_id,url from sources_manifest").fetchall())
    drawn = {r[0] for r in con.execute("select distinct source_id from draws").fetchall()}
    banned_hosts = {host_of(url.get(s, "")).removeprefix("www.") for s in banned if s in drawn}
    digits = {g for (g,) in con.execute("select game_id from games where mechanic_family='digits_draw'").fetchall()}
    key = lambda g, m, t: (nums(m) if g in digits else tuple(sorted(nums(m)))) or tuple(nums(t))
    cand = []
    for p in PARTS:
        d = pd.read_parquet(p / "draws.parquet")
        m = pd.read_csv(p / "sources_manifest.csv", dtype=str, keep_default_na=False)
        rights = {str(r.iloc[0]).removeprefix("www."): r.iloc[1] for _, r in pd.read_csv(p / "rights.csv", dtype=str, keep_default_na=False).iterrows()}
        u = dict(zip(m.source_id, m.url))
        info = m.set_index("source_id")
        out = set()
        for s in d.source_id.unique():
            h = host_of(u[s])
            if s in banned:      # leída después, la web lo prohíbe: cuenta en la estadística si nadie más trae el sorteo, pero no se lista
                continue
            if rights.get(h.removeprefix("www.")) == "restricted" or h.removeprefix("www.") in banned_hosts:
                # una copia de archivo de cuando la web aún no tenía esa prohibición sí vale; el colector lo deja escrito y probado en license_or_terms
                old_page = "web.archive.org" in u[s] and info.zenodo_tier[s] == "public_facts_only" and "silent_or_unclear" in info.license_or_terms[s]
                if not old_page:
                    out.add(s)
        if out:
            print(p.name, "fuera, su fuente prohíbe republicar:", d[d.source_id.isin(out)].groupby("game_id").size().to_dict())
            d = d[~d.source_id.isin(out)]
        rank = {s: 9 if s in banned else 2 if any(t in host_of(u[s]) for t in THIRD) else 0 for s in d.source_id.unique()}
        cand.append((p.name, d.assign(_rank=d.source_id.map(rank), _url=d.source_id.map(u)), m))
    al = pd.concat([d for _, d, _ in cand], ignore_index=True)
    for c in ("main_numbers", "bonus_numbers", "ticket_number_str", "extra_label", "draw_number", "main_numbers_drawn_order", "jackpot_currency", "supplemental_source_ids"):
        al[c] = al[c].fillna("").astype(str)
    for g, src, before in BAD:
        al = al[~((al.game_id == g) & al.source_id.str.startswith(src) & (al.draw_date.astype(str) < before))]
    cut = al.game_id.isin(CUT_BONUS) & al._url.str.contains("lotterypredictor")
    al.loc[cut, "bonus_numbers"], al.loc[cut, "_rank"] = "", 3
    al = al.sort_values(["draw_id", "_rank"], kind="stable")
    games = sorted(al.game_id.unique())
    old = {}
    by_day = defaultdict(set)
    at, by_slot = {}, defaultdict(list)
    for r in con.execute("select draw_id,game_id,draw_date,main_numbers,bonus_numbers,ticket_number_str,extra_label,draw_number,source_id,main_numbers_drawn_order from draws where game_id in (select unnest(?))", [games]).fetchall():
        old[r[0]] = r
        by_day[(r[1], str(r[2])[:10])].add(key(r[1], r[3], r[5]))
        by_slot[(r[1], str(r[2])[:10], r[6])].append(r[0])
        at[(r[1], str(r[2])[:10], key(r[1], r[3], r[5]))] = r
    log, rows, conflicts = Counter(), [], []
    stats = defaultdict(Counter)
    groups = defaultdict(list)
    cols = list(al.columns)
    I, G, D, M, T, L = (cols.index(c) for c in ("draw_id", "game_id", "draw_date", "main_numbers", "ticket_number_str", "extra_label"))
    moved = Counter()
    for t in zip(*(al[c].tolist() for c in cols)):
        # cada fuente numera a su manera los sorteos de un mismo día: si esa combinación ya está ese día con otro número de orden, es esa fila
        if t[G] not in digits and t[G] not in SESSION_FIXED:
            k = key(t[G], t[M], t[T])
            e, same = old.get(t[I]), at.get((t[G], str(t[D])[:10], k))
            if len(k) >= 4 and same and same[0] != t[I] and (e is None or key(t[G], e[3], e[5]) != k):
                moved[t[G]] += 1
                t = t[:I] + (same[0],) + t[I + 1:]
        groups[t[I]].append(t)
    print("emparejados por sus números y no por el orden:", dict(moved))
    for did, ts in groups.items():
        recs = [dict(zip(cols, t)) for t in ts]
        r = recs[0]
        g, day = r["game_id"], str(r["draw_date"])[:10]
        k = key(g, r["main_numbers"], r["ticket_number_str"])
        e = old.get(did)
        if e is None:
            what = "repetido_con_otra_etiqueta" if k in by_day[(g, day)] else "nuevo"
            if what == "nuevo" and g not in digits and len(k) >= 4:      # el mismo sorteo, con la fecha corrida un día
                near = [at[q] for x in (-1, 1) if (q := (g, str(date.fromisoformat(day) + timedelta(x)), k)) in at]
                if near:
                    what = "repetido_con_otra_fecha"
                    if near[0][8] in banned and near[0][0] not in groups:
                        what, e, did = "sustituye", near[0], near[0][0]
                        log["de_ellos_con_fecha_corrida"] += 1
                        r.update(draw_id=did, draw_date=str(e[2])[:10], draw_year=int(str(e[2])[:4]))
        elif e[8] not in banned:
            what = "ya_publicable"
            if k != key(g, e[3], e[5]):
                what = "ya_publicable_distinto"
                conflicts.append([did, what, e[8], e[3], r["source_id"], r["main_numbers"]])
        else:
            ek = key(g, e[3], e[5])
            swapped = r["_rank"] == 0 or g in SESSION_FIXED
            same = [x for x in recs if key(g, x["main_numbers"], x["ticket_number_str"]) == ek]
            if same:
                r, what = same[0], "sustituye"
            elif swapped and k in by_day[(g, day)]:
                what = "sustituye_sesion_corregida"
            elif len(by_slot[(g, day, e[6])]) > 1:      # varios sorteos ese día sin etiqueta: el número de orden no basta para saber cuál es
                what = "retenido_varios_ese_dia"
                conflicts.append([did, what, e[8], e[3], r["source_id"], r["main_numbers"]])
            elif any(c in host_of(url.get(e[8], "")) for c in COMPILERS):
                what = "sustituye_distinto"
                conflicts.append([did, what, e[8], e[3], r["source_id"], r["main_numbers"]])
            else:
                what = "retenido_distinto_de_la_loteria"
                conflicts.append([did, what, e[8], e[3], r["source_id"], r["main_numbers"]])
        log[what] += 1
        stats[g][what] += 1
        if what in ("nuevo", "sustituye", "sustituye_distinto", "sustituye_sesion_corregida"):
            if e is not None:      # mismo formato que la fila que sustituye, para que se fundan
                r["extra_label"], r["draw_number"] = e[6] or r["extra_label"], r["draw_number"] or ""
                if what == "sustituye":
                    r["main_numbers"] = e[3] or r["main_numbers"]
                    if nums(r["bonus_numbers"]) == nums(e[4]):
                        r["bonus_numbers"] = e[4] or ""
            r["supplemental_source_ids"] = ""
            if pd.isna(r["jackpot_local"]) and pd.isna(r["total_prize_pool_local"]):
                r["jackpot_currency"] = ""      # sin importe, la moneda solo estorba al completar con la fila anterior
            rows.append(r)
    df = pd.DataFrame(rows)
    df["draw_date"] = df.draw_date.astype(str).str[:10]
    money = dict(con.execute("select game_id,ticket_price_currency from games").fetchall())
    other = (df.jackpot_currency != "") & (df.jackpot_currency != df.game_id.map(money)) & (df.draw_date >= "2009")
    df.loc[other, ["jackpot_local", "jackpot_currency"]] = [float("nan"), ""]      # el bote en la moneda de otro país participante
    print("botes en otra moneda, fuera:", df[other].groupby("game_id").size().to_dict())
    df = no_echoes(df, old, digits)
    same = {r for (r,) in con.execute("select game_id from game_rule_regimes where bonus_pick_m>0 group by 1 having bool_and(bonus_from_same_pool)").fetchall()}
    twice = [g in same and bool(set(nums(m)) & set(nums(b))) for g, m, b in zip(df.game_id, df.main_numbers, df.bonus_numbers)]
    df.loc[twice, "bonus_numbers"] = ""      # del mismo bombo no puede salir dos veces: la bola extra está mal
    df, regimes, years = rules_and_years(con, df)
    man = pd.concat([m for _, _, m in cand], ignore_index=True).drop_duplicates("source_id")
    man = man[man.source_id.isin(set(df.source_id))]
    OUT.mkdir(parents=True, exist_ok=True)
    df[SCHEMAS["draws"]].to_parquet(OUT / "draws.parquet", index=False)
    man[SCHEMAS["sources_manifest"]].assign(agent_slug=OUT.name).to_csv(OUT / "sources_manifest.csv", index=False)
    # filas de la base que son de otro juego: Illinois Lotto 7 (7 de 39, miércoles) copiado como Lotto con una bola menos
    lotto = {x[:10] for x in df[(df.game_id == "us_il_lotto") & df.source_id.str.startswith("w6_wb_")].draw_date}
    wrong = [r[0] for r in old.values() if r[1] == "us_il_lotto" and lotto and "1987-04-22" <= str(r[2])[:10] <= "1988-05-04" and str(r[2])[:10] not in lotto]
    moved = salvador_dates(old)
    full = con.execute("select * from draws where game_id='sv_lotra'").df().set_index("draw_id", drop=False)
    sv = pd.DataFrame([{**full.loc[did].to_dict(), **new} for did, new in moved])
    assert sv.draw_id.is_unique and not set(sv.draw_date) & set(df[df.game_id == "sv_lotra"].draw_date)
    df = pd.concat([df, sv], ignore_index=True)
    df[SCHEMAS["draws"]].to_parquet(OUT / "draws.parquet", index=False)
    print("Lotra de El Salvador, fecha corregida:", len(sv))
    pd.DataFrame([{"draw_id": i, "motivo": "no es de este juego: falta en el archivo oficial de esos años"} for i in wrong]
                 + [{"draw_id": i, "motivo": "fecha de cobro en lugar de la del sorteo; entra con la fecha de la lista oficial"} for i, _ in moved]).to_csv(OUT / "remove_draws.csv", index=False)
    print("filas de la base que sobran:", len(wrong) + len(moved))
    regimes.reindex(columns=SCHEMAS["game_rule_regimes"]).to_csv(OUT / "game_rule_regimes.csv", index=False)
    years.reindex(columns=SCHEMAS["games"]).to_csv(OUT / "games.csv", index=False)
    pd.DataFrame(conflicts, columns="draw_id que_pasa fuente_anterior antes fuente_nueva ahora".split()).to_csv(OUT / "conflicts.csv", index=False)
    pd.DataFrame([{"game_id": g, **c} for g, c in stats.items()]).fillna(0).to_csv(OUT / "by_game.csv", index=False)
    print([p.name for p in PARTS]); print(dict(log)); print(df.groupby("_rank").size().to_dict())


if __name__ == "__main__":
    main()
