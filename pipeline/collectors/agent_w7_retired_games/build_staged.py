"""Da ficha propia a los juegos que no estaban en la base: retirados (Illinois, Indiana, Maryland, Eslovaquia, Croacia), tres 4D de Borneo, la lotería del norte de Vietnam y varios de América Latina y España.

Los sorteos vienen de los otros_juegos.parquet que dejaron los colectores agent_w6_*. Escribe data/staged/agent_w7_retired_games/.
Se quedan fuera, a propósito:
- mo_mark_six: en Macao no hay ninguna lotería autorizada con ese nombre;
- us_il_fortune_hunt (claves para entrar en un concurso de televisión) y us_in_5_card_cash (naipes, no números);
- es_la_quiniela (resultados de fútbol) y pa_sorteo_extraordinario (seis sorteos).
Uso: .venv/bin/python pipeline/collectors/agent_w7_retired_games/build_staged.py
"""
import hashlib, json, re, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pipeline.schema import SCHEMAS

ST, SLUG = ROOT / "data/staged", "agent_w7_retired_games"
OUT = ST / SLUG
US, EU, AS, AM = "agent_w6_us_a", "agent_w6_hist_europa", "agent_w6_hist_asia_africa", "agent_w6_hist_america"
TODAY = "2026-12-24"      # hay páginas que ya enseñan la fecha del siguiente sorteo
IN, MD, IL, SK, HR = "us_indiana_lottery", "us_maryland_lottery", "us_illinois_lottery", "sk_tipos", "hr_hrvatska_lutrija"
MX, MB, DG, KN, HY, PR = "matrix_draw", "matrix_plus_bonus", "digits_draw", "keno_style", "hybrid", "passive_raffle_ticket"
# juego: carpeta, nombres allí, operador, país, nombre, nombre propio, tipo, estreno, final, frecuencia, k, desde, hasta, extra (mismo bombo), moneda, texto
GAMES = {
    "us_in_lucky_5": (US, ["us_in_lucky_5"], IN, "US", "Indiana Lucky 5", "Lucky 5", MX, 1993, 2004, "daily", 5, 1, 36, 0, "USD", "Retired Hoosier Lottery game: five numbers from 1 to 36. The lottery's own yearly files list its draws from 1993 to February 2004."),
    "us_in_lotto_cash": (US, ["us_in_lotto_cash"], IN, "US", "Indiana Lotto Cash", "Lotto Cash", MX, 1990, 1994, "weekly", 6, 1, 44, 0, "USD", "Indiana's first lotto: six numbers from 1 to 44, drawn from May 1990 until Hoosier Lotto took its place in October 1994."),
    "us_in_cash_4_life": (US, ["us_in_cash_4_life_in"], IN, "US", "Indiana Cash 4 Life (1999-2000)", "Cash 4 Life", MX, 1998, 2000, "daily", 4, 0, 99, 0, "USD", "Retired multi-state game: four two-digit numbers from 00 to 99. It has nothing to do with the later Cash4Life."),
    "us_in_daily_millions": (US, ["us_in_daily_millions"], IN, "US", "Daily Millions", "Daily Millions", HY, 1996, 1998, "daily", 6, 1, 21, 0, "USD", "Retired multi-state game with three colours: two red, two white and two blue balls, each colour numbered from 1 to 21. The same number can come out in more than one colour."),
    "us_lotto_america_1990": (US, ["us_lotto_america_orig"], "us_musl_powerball", "US", "Lotto America (1990-1992)", "Lotto America", MX, 1990, 1992, "twice_weekly", 6, 1, 54, 0, "USD", "The multi-state game that came before Powerball: six numbers from 1 to 54. Powerball replaced it in April 1992."),
    "us_il_lotto_7": (US, ["us_il_lotto_7"], IL, "US", "Illinois Lotto 7", "Lotto 7", MX, 1987, 1988, "weekly", 7, 1, 39, 0, "USD", "Short-lived Illinois game: seven numbers from 1 to 39, drawn on Wednesdays from April 1987 to May 1988."),
    "us_md_lotto": (US, ["us_md_lotto"], MD, "US", "Maryland Lotto", "Lotto", MX, None, 2006, "twice_weekly", 6, 1, 49, 0, "USD", "Retired Maryland game: six numbers from 1 to 49, drawn on Wednesdays and Saturdays until Multi-Match replaced it in 2006. Only the draws from 1997 to 2000 have been recovered."),
    "sk_sportka": (EU, ["sk_sportka_retired_tah1", "sk_sportka_retired_tah2"], SK, "SK", "Slovakia Športka", "Športka", MB, 1994, 2002, "weekly", 6, 1, 49, 1, "SKK", "Slovakia's own Športka after it split from the Czech game in June 1994. Each draw day had two draws of six numbers from 1 to 49, plus an extra ball. It ended in September 2002."),
    "sk_mates": (EU, ["sk_mates_retired"], SK, "SK", "Slovakia Mates", "Mates", MX, 1994, 2002, "weekly", 5, 1, 35, 0, "SKK", "Retired Slovak game: five numbers from 1 to 35, drawn from January 1994 to September 2002."),
    "sk_sanca": (EU, ["sk_sanca_retired"], SK, "SK", "Slovakia Šanca", "Šanca", DG, 1996, 2002, "weekly", 6, 0, 9, 0, "SKK", "Retired Slovak game with a six-digit number, drawn from January 1996 to September 2002."),
    "sk_tipos_bingo": (EU, ["sk_tipos_bingo_retired"], SK, "SK", "Slovakia TIPOS Bingo", "TIPOS-BINGO", HY, 1999, 2007, "weekly", None, 1, 75, 0, "SKK", "Retired Slovak bingo with 75 balls. Between 44 and 48 numbers came out in each draw, from January 1999 to December 2007."),
    "hr_bingo_plus": (EU, ["hr_bingo_plus"], HR, "HR", "Croatia Bingo Plus", "Bingo Plus", DG, 2005, 2006, "weekly", 7, 0, 9, 0, "HRK", "Croatian game with a seven-digit number. The lottery's own file lists 23 draws, from September 2005 to February 2006."),
    "hr_tv_bingo": (EU, ["hr_tv_bingo_15_90"], HR, "HR", "Croatia TV Bingo", "TV Bingo", HY, None, None, "weekly", None, 1, 90, 0, "HRK", "Croatian television bingo with 90 balls. How many numbers came out changed from one draw to the next. Only the draws of 2004 have been recovered."),
    "my_stc_4d": (AS, ["my_stc_4d"], "my_sandakan_turf_club", "MY", "Sandakan 4D (STC)", "Sandakan Turf Club 4D", DG, None, None, "three_times_weekly", 4, 0, 9, 0, "MYR", "Four-digit game from Sandakan, on the Malaysian side of Borneo. The figures here use the first prize; each draw also has a second, a third and 20 smaller prizes."),
    "my_cashsweep_4d": (AS, ["my_cashsweep_4d"], "my_special_cashsweep", "MY", "Special CashSweep 4D", "Special CashSweep", DG, None, None, "three_times_weekly", 4, 0, 9, 0, "MYR", "Four-digit game from Sarawak, on the Malaysian side of Borneo. The figures here use the first prize; each draw also has a second, a third and 20 smaller prizes."),
    "my_sabah88_4d": (AS, ["my_sabah88_4d"], "my_sabah_88", "MY", "Sabah 88 4D", "Sabah 88", DG, None, None, "three_times_weekly", 4, 0, 9, 0, "MYR", "Four-digit game from Sabah, on the Malaysian side of Borneo. The figures here use the first prize; each draw also has a second, a third and 20 smaller prizes."),
    "ar_telekino": (AM, ["ar_telekino"], "ar_caja_popular_tucuman", "AR", "Telekino", "Telekino", MX, None, None, "weekly", 15, 1, 25, 0, "ARS", "Argentine Sunday game played with printed cards: 15 numbers come out of 25."),
    "ar_quiniela_poceada": (AM, ["ar_quiniela_poceada_caba"], "ar_lotba", "AR", "Quiniela Poceada (Buenos Aires City)", "Quiniela Poceada", KN, None, None, "daily", 20, 0, 99, 0, "ARS", "Buenos Aires game: 20 different two-digit numbers come out, from 00 to 99, and players choose eight."),
    "ar_quiniela_plus": (AM, ["ar_quiniela_plus_pba"], "ar_loteria_provincia_ba", "AR", "Quiniela Plus (Buenos Aires Province)", "Quiniela Plus", KN, None, None, "daily", 20, 0, 99, 0, "ARS", "Game of the province of Buenos Aires: 20 different two-digit numbers come out, from 00 to 99, and players choose eight."),
    "mx_sorteo_especial": (AM, ["mx_sorteo_especial"], "mx_lotenal", "MX", "Sorteo Especial", "Sorteo Especial", PR, None, None, "monthly", None, None, None, 0, "MXN", "Ticket draw of Mexico's national lottery, held on chosen dates. The number shown is the first prize."),
    "es_loteria_nacional": (AM, ["es_loteria_nacional"], "es_selae", "ES", "Lotería Nacional (Thursday and Saturday)", "Lotería Nacional", PR, None, None, "twice_weekly", None, None, None, 0, "EUR", "Spain's ordinary ticket lottery, drawn on Thursdays and Saturdays. The number shown is the first prize."),
    "pa_gordito_del_zodiaco": (AM, ["pa_gordito_del_zodiaco"], "pa_lnb", "PA", "Gordito del Zodíaco", "Gordito del Zodíaco", PR, None, None, "monthly", None, None, None, 0, "PAB", "Monthly ticket draw of Panama's national lottery. The number shown is the first prize."),
    "co_super_astro": (AM, ["co_super_astro"], "co_coljuegos", "CO", "Super Astro", "Super Astro", PR, None, None, "twice_daily", None, None, None, 0, "COP", "Colombian game drawn twice a day, called Sol and Luna: a four-digit number and a sign of the zodiac."),
    "do_loteria_nacional_billetes": (AM, ["do_loteria_nacional_billetes"], "do_loteria_nacional", "DO", "Lotería Nacional Tickets (Dominican Republic)", "Billetes de la Lotería Nacional", PR, None, None, "weekly", None, None, None, 0, "DOP", "Traditional ticket draw of the Dominican national lottery. The number shown is the first prize."),
    "vn_xo_so_mien_bac": (AS, ["vn_xsmb_kien_thiet"], "vn_xo_so_kien_thiet", "VN", "Northern Vietnam Lottery (XSMB)", "Xổ số miền Bắc", PR, None, None, "daily", 5, 0, 9, 0, "VND", "Daily ticket lottery of northern Vietnam, with a five-digit special prize. The south has its own draws."),
}
OPERATORS = [
    ("my_sandakan_turf_club", "Sandakan Turf Club", "https://www.check4d.org/"),
    ("my_special_cashsweep", "Special CashSweep (Sarawak)", "https://www.check4d.org/"),
    ("my_sabah_88", "Sabah 88", "https://www.check4d.org/"),
    ("ar_caja_popular_tucuman", "Caja Popular de Ahorros de Tucumán", "https://observatoriodesorteos.com.ar/"),
]


def nums(v):
    return [int(x) for x in re.findall(r"\d+", str(v or ""))]


def main():
    man = pd.concat([pd.read_csv(ST / a / "sources_manifest.csv", dtype=str, keep_default_na=False) for a in (US, EU, AS, AM)])
    by_path, by_id, by_url = ({r[c]: r for r in man.to_dict("records")} for c in ("local_path", "source_id", "url"))
    # páginas archivadas que el colector guardó con su dirección y sus condiciones, pero que no usó en el catálogo principal
    for m in json.loads((ROOT / "data/raw" / US / "wayback_early/_meta_early_wb_publishable.json").read_text()):
        by_path.setdefault(m["local_path"], {**m, "license_or_terms": f"{m['rights_class']}: archived copy, terms checked at {m['terms_evidence']}", "zenodo_tier": "public_facts_only"})
    raw = {a: pd.read_parquet(ST / a / "otros_juegos.parquet").fillna("") for a in (US, EU, AS, AM)}
    raw[EU] = raw[EU].rename(columns={"game_slug": "game_id"})
    used, draws, games, regs = {}, [], [], []

    def source(a, r):
        if a == EU:
            tag = r["source_url"].rsplit("=", 1)[-1] if "tipos.sk" in r["source_url"] else Path(r["source_url"]).stem.lower()
            path = next(p for p in (ROOT / "data/raw" / EU).rglob("*") if p.is_file() and (p.name == f"{tag}.csv" or p.stem.replace("hr_", "").startswith(tag) and p.suffix == ".xls"))
            path, sid, url = str(path.relative_to(ROOT)), f"w7_eu_{re.sub(r'[^a-z0-9]', '', tag)}", r["source_url"]
            base = by_url.get(url) or next(m for m in by_id.values() if ("tipos.sk" if "tipos.sk" in url else "lutrija.hr") in m["url"])
        elif a == AM:
            base = by_id[r["source_id"]]; path, sid, url = base["local_path"], "w7_" + r["source_id"].removeprefix("w6_"), base["url"]
        else:
            path, base = r["source_file"], by_path.get(r["source_file"]) or by_id.get(r["source_id"])
            assert base, r["source_file"]
            sid, url = "w7_" + base["source_id"].removeprefix("w6_"), base["url"]
        if sid not in used:
            f = ROOT / path
            used[sid] = {**base, "source_id": sid, "agent_slug": SLUG, "url": url, "local_path": path, "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                         "file_bytes": f.stat().st_size, "record_count": 0, "notes": "Games outside the main catalogue, read from the same archive files."}
            if a == EU:
                used[sid]["title"] = f"{'TIPOS' if 'tipos.sk' in url else 'Hrvatska lutrija'} official archive file: {tag}"
        used[sid]["record_count"] += 1
        return sid

    def add(gid, a, slugs, lo, hi, k, digits, label=False):
        n = 0
        x = raw[a][raw[a].game_id.isin(slugs)].sort_values(["draw_date", "game_id"])
        for r in x.to_dict("records"):
            m, b, d = nums(r["main_numbers"]), nums(r["bonus_numbers"]), str(r["draw_date"])[:10]
            passive = GAMES.get(gid, [None] * 7)[6] == PR
            if passive and not m and re.fullmatch(r"\d{4,7}", str(r.get("ticket_number_str", ""))) and d <= TODAY:
                part = r["draw_id"].split("_")[-2]
                sign = re.search(r"sign=(\w+)", r["extra_label"])
                draws.append({"draw_id": r["draw_id"], "game_id": gid, "iso2": r["iso2"], "draw_date": d, "draw_year": int(d[:4]), "draw_number": str(r["draw_number"]),
                              "ticket_number_str": r["ticket_number_str"], "extra_label": f'{{"draw_name":"{part.title()}","sign":"{sign[1]}"}}' if sign else r["extra_label"],
                              "source_id": source(a, r)}); n += 1
                continue
            odd = d > TODAY or not m or min(m) < lo or max(m) > hi or (k and len(m) != k) or (not digits and gid != "us_in_daily_millions" and len(set(m)) < len(m))
            if odd:
                print("fuera, dato roto:", gid, d, m); continue
            j = slugs.index(r["game_id"]) + 1
            show = lambda v: "[" + ",".join(map(str, v if digits or gid == "us_in_daily_millions" else sorted(v))) + "]" if v else ""
            draws.append({"draw_id": f"{gid}_{d}_{j}", "game_id": gid, "iso2": r["iso2"], "draw_date": d, "draw_year": int(d[:4]), "draw_number": str(r.get("draw_number", "")),
                          "main_numbers": show(m), "bonus_numbers": show(b), "ticket_number_str": "".join(map(str, m)) if GAMES.get(gid, [None] * 7)[6] == PR else "",
                          "extra_label": f'{{"tah":{j}}}' if len(slugs) > 1 else "", "source_id": source(a, r)}); n += 1
        return n

    for g, (a, slugs, op, iso, name, native, fam, first, last, freq, k, lo, hi, extra, cur, text) in GAMES.items():
        n = add(g, a, slugs, lo, hi, k, fam in (DG, PR))
        ds = [d["draw_date"] for d in draws if d["game_id"] == g]
        print(f"{g:24} {n:6} {min(ds)} {max(ds)}")
        url = next(used[d["source_id"]]["url"] for d in draws if d["game_id"] == g).split(" (original")[0]
        pool = hi - lo + 1 if hi else None
        games.append({"game_id": g, "operator_id": op, "iso2": iso, "game_name": name, "native_name": native, "is_national_flagship": False, "mechanic_family": fam,
                      "launch_year": first, "end_year": last, "status": "retired" if last or g == "hr_tv_bingo" else "active", "draw_frequency": freq, "current_main_pick_k": k,
                      "current_main_pool_n": pool, "current_bonus_pick_m": extra, "current_bonus_pool_b": extra and pool, "bonus_from_same_pool": bool(extra),
                      "ticket_price_currency": cur, "tradition_and_context": text, "source_urls": url})
        regs.append({"regime_id": f"{g}_r01", "game_id": g, "effective_from": min(ds), "effective_to": max(ds) if last else "", "main_pick_k": k, "main_pool_n": pool,
                     "main_min_val": lo, "main_max_val": hi, "bonus_pick_m": extra, "bonus_pool_b": extra and pool, "bonus_from_same_pool": bool(extra),
                     "bonus_min_val": lo if extra else None, "bonus_max_val": hi if extra else None, "currency_code": cur, "source_url": url})
    # el KENO 10 de 1995-1998 es el mismo juego que ya estaba desde 2000 (20 de 80): solo se alarga hacia atrás
    print("sk_keno_10 antiguo", add("sk_keno_10", EU, ["sk_keno10_old_1995_1998"], 1, 80, 20, False))
    games.append({"game_id": "sk_keno_10", "launch_year": 1995}); regs.append({"regime_id": "sk_keno_10_r01", "game_id": "sk_keno_10", "effective_from": "1995-11-20"})
    ops = [{"operator_id": i, "iso2": i[:2].upper(), "participating_iso2": i[:2].upper(), "operator_name": n, "native_name": n, "status": "active", "ownership_type": "other", "source_urls": u} for i, n, u in OPERATORS]
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(draws)
    assert df.draw_id.is_unique
    df.reindex(columns=SCHEMAS["draws"]).to_parquet(OUT / "draws.parquet", index=False)
    for t, x in (("games", games), ("game_rule_regimes", regs), ("operators", ops), ("sources_manifest", list(used.values()))):
        x = pd.DataFrame(x).reindex(columns=SCHEMAS[t])
        x = x.apply(lambda c: c.astype("Int64") if c.dtype == float else c)
        x.to_csv(OUT / f"{t}.csv", index=False)
    print(len(df), "sorteos,", len(used), "fuentes")


if __name__ == "__main__":
    main()
