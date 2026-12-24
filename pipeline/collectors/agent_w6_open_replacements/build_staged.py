"""Pasa a la tabla de sorteos los archivos de descarga libre de download.py y el histórico italiano de silop.it.
Escribe data/staged/agent_w6_open_replacements/. Quien decide qué fila entra es agent_w6_official_recovery/build_staged.py."""
import gzip, json, re, sys
from pathlib import Path
import duckdb, openpyxl, pandas as pd
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT))
from pipeline.schema import SCHEMAS, sha256_file, utc_now_iso
from pipeline.collectors.agent_w6_us_a.historia_parsers import extract_expertlotto_zip
from pipeline.collectors.agent_w6_open_replacements.download import E3, E4
from pipeline.collectors.agent_w6_open_replacements.download_le import MORE, SPECS
BASE = ROOT / "data/backup_pre_w6/db/lottery_atlas.duckdb"
NAME = "agent_w6_open_replacements"; RAW = ROOT / "data/raw" / NAME; OUT = ROOT / "data/staged" / NAME
FREE = "silent_or_unclear: EBAYA (Paris) free Excel download; its /excel-downloads/ page states: \"The files are free to use; please mention the source if you publish your analysis.\""
NONE = "silent_or_unclear: https://www.expertlotto.com/en/features/lotteries.htm invites everyone to download the files; no Terms of Use page and no prohibition on republishing draw results"
SILOP = "silent_or_unclear: www.silop.it publishes the CSV for download with no terms of use"
X = {  # archivo de EBAYA: juego, bolas (0 = cifras), extra
    "mississippi-cash-3": ("us_ms_cash_3", 0, 0), "new-jersey-pick-3": ("us_nj_pick_3", 0, 0), "texas-pick-3": ("us_tx_pick_3", 0, 0), "virginia-pick-3": ("us_va_pick_3", 0, 0),
    "mississippi-cash-4": ("us_ms_cash_4", 0, 0), "new-jersey-pick-4": ("us_nj_pick_4", 0, 0), "texas-daily-4": ("us_tx_daily_4", 0, 0), "virginia-pick-4": ("us_va_pick_4", 0, 0),
    "virginia-pick-5": ("us_va_pick_5", 0, 0), "idaho-cash": ("us_id_idaho_cash", 5, 0), "lotto-texas": ("us_lotto_texas", 6, 0), "mississippi-cash-pop": ("us_ms_cash_pop", 1, 0),
    "mississippi-match-5": ("us_ms_match_5", 5, 0), "ohio-rolling-cash-5": ("us_oh_rolling_cash_5", 5, 0), "texas-all-or-nothing": ("us_tx_all_or_nothing", 12, 0),
    "texas-cash-five": ("us_tx_cash_five", 5, 0), "texas-two-step": ("us_tx_two_step", 4, 1), "virginia-bank-a-million": ("us_va_bank_a_million", 6, 1), "virginia-cash-5": ("us_va_cash_5", 5, 0)}
Z = {  # archivo de ExpertLotto: juego, bolas, extra, en orden, sesiones por día
    "allornothing_tx": ("us_tx_all_or_nothing", 12, 0), "cash5_nj": ("us_nj_cash_5", 5, 0), "cash5_tx": ("us_tx_cash_five", 5, 0), "cash5_va": ("us_va_cash_5", 5, 0), "classic47_mi": ("us_mi_lotto_47", 6, 0),
    "fantasy5_mi": ("us_mi_fantasy_5", 5, 0), "lotto_tx": ("us_lotto_texas", 6, 0), "pick3_nj": ("us_nj_pick_3", 3, 0), "pick4_nj": ("us_nj_pick_4", 4, 0), "pick6_nj": ("us_nj_pick_6", 6, 0),
    "rollingcash5_oh": ("us_oh_rolling_cash_5", 5, 0), "twostep_tx": ("us_tx_two_step", 4, 1), "megamillions_multistate": ("us_mega_millions", 5, 1),
    "tattslotto_au": ("au_saturday_lotto", 6, 2), "ozlotto_au": ("au_oz_lotto", 7, 3), "powerball_au": ("au_powerball", 7, 1), "thursdaypowerball_au": ("au_powerball", 5, 1),
    "setforlife_au": ("au_set_for_life", 7, 2), "lotto_au": ("au_weekday_windfall", 6, 2)}
WHEELS = [("BA", "Bari"), ("CA", "Cagliari"), ("FI", "Firenze"), ("GE", "Genova"), ("MI", "Milano"), ("NA", "Napoli"), ("PA", "Palermo"), ("RM", "Roma"), ("TO", "Torino"), ("VE", "Venezia"), ("RN", "Nazionale")]
VN = {"vn_vietlott_mega_645": "power645", "vn_vietlott_power_655": "power655"}
LE = "LotteryExtreme publishes no Terms of Use, Legal Notice, or Disclaimer (/terms, /disclaimer return HTTP 404); silent_or_unclear"
DATE = re.compile(r"(\d{4})-(\d\d)-(\d\d)|(\d\d)[./](\d\d)[./](\d{4})")      # en Estados Unidos, el mes va antes
rows, man, seen = [], [], set()
def js(v): return "[" + ",".join(map(str, v)) + "]"
def add(g, day, main, sid, ses="", bonus=(), digits=False, extra=None, order=False, did=None):
    did = did or f"{g}_{day}_{ses or 1}"
    if did in seen: return
    seen.add(did)
    rows.append(dict(draw_id=did, game_id=g, iso2=g[:2].upper(), draw_date=day, draw_year=int(day[:4]), main_numbers=js(main), main_numbers_drawn_order=js(main) if digits or order else "", bonus_numbers=js(bonus) if bonus else "",
        ticket_number_str="".join(map(str, main)) if digits else "", extra_label=json.dumps(extra or ({"session": ses} if ses else ""), separators=(",", ":")) if extra or ses else "", source_id=sid))
def source(sid, title, url, path, terms, n):
    man.append(dict(source_id=sid, agent_slug=NAME, title=title, url=url, local_path=str(path.relative_to(ROOT)), sha256=sha256_file(path), file_bytes=path.stat().st_size, accessed_at=utc_now_iso(), license_or_terms=terms, zenodo_tier="public_facts_only", record_count=n, notes="Third-party archive, not the lottery itself."))
def main():
    con = duckdb.connect(str(BASE), read_only=True); miss = {}
    base = {(g, str(d)[:10], tuple(sorted(json.loads(m)))): (i, len(json.loads(b)) if b else 0, x or "") for i, g, d, m, b, x in con.execute("select draw_id,game_id,draw_date,main_numbers,bonus_numbers,extra_label from draws where main_numbers<>'' and game_id in (select unnest(?))",
        [sorted({v[0] for v in [*X.values(), *Z.values()]} | set(SPECS) | {g.split('@')[0] for g in MORE} | {"it_lotto_ruote", *VN})]).fetchall()}
    for f, (g, k, b) in X.items():
        p = RAW / f"ebaya/{f}.xlsx"; sid, n = f"w6_open_{f.replace('-', '_')}", len(rows)
        t = list(openpyxl.load_workbook(p, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True)); h = t[0]
        ses, bon = h.index("Draw") if "Draw" in h else None, h.index("Bonus") if "Bonus" in h else None
        num = [i for i, c in enumerate(h) if re.fullmatch(r"(Digit|Number) \d+", str(c))]; assert k == 0 or len(num) == k, (f, h)
        for r in t[1:]:
            v = [r[i] for i in num]
            if any(x is None for x in v): continue
            add(g, str(r[0])[:10], v if not k else sorted(v), sid, r[ses].lower() if ses is not None else "", [r[bon]] if b and r[bon] is not None else (), not k)
        host = "3-digit-lottery.com" if f in E3 else "4-digit-lottery.com" if f in E4 else "lottery-winners-numbers.com"
        source(sid, f"{host} — {f.replace('-', ' ').title()} results, free Excel file", f"https://{host}/download/{f}-results.xlsx", p, FREE, len(rows) - n)
    for f, (g, k, b) in Z.items():
        p = RAW / f"expertlotto/{f}.zip"; sid, n = f"w6_open_el_{f}", len(rows); dig = f.startswith("pick") and k < 5
        try: d = extract_expertlotto_zip(p, k, b, not dig and k < 20)
        except Exception as e: print("no se lee", f, e); continue
        day = {}
        for iso, m, bn in d: day.setdefault(iso, []).append((m, bn))
        two = max(map(len, day.values()))
        print(f, len(d), min(day), max(day), "por día", two, d[0], d[-1])
        names = {2: ["day", "night"] if g.startswith("us_va") else ["midday", "evening"], 4: ["morning", "day", "evening", "night"]}.get(two)
        for iso, l in day.items():
            if g == "us_lotto_texas" and "2003-05-07" <= iso <= "2006-04-22": continue      # entonces eran 5 bolas y una extra, y el archivo las mezcla
            for i, (m, bn) in enumerate(l):
                if names and len(l) < two and two == 4: continue
                add(g, iso, m, sid, (names[i] if len(l) == two else names[-1]) if names else "", bn, dig)
        source(sid, f"ExpertLotto.com — {g} history file", "https://www.expertlotto.com/en/features/lotteries.htm", p, NONE, len(rows) - n)
    p = ROOT / "data/raw/agent_w2_europe_draws_expansion/italy/it_lotto_1871_2016_silop.csv"; n = len(rows)
    for line in p.read_text(encoding="latin1").splitlines()[1:]:
        c = line.split(";"); d = "-".join(reversed(c[0].split("/")))
        if d < "1939-01-07": continue      # lo anterior ya está en la base con esta misma fuente
        for i, (w, name) in enumerate(WHEELS):
            v = [int(x or 0) for x in c[1 + 5 * i:6 + 5 * i]]
            if len(v) == 5 and all(1 <= x <= 90 for x in v): add("it_lotto_ruote", d, v, "w6_open_silop_it_lotto", w, extra={"wheel": w, "wheel_name": name}, order=True)
    source("w6_open_silop_it_lotto", "silop.it — Gioco del Lotto, all wheels, 1871-2016 (CSV)", "http://www.silop.it/archivi/lottoItalia/archivio_dal1871_al08032016.csv", p, SILOP, len(rows) - n)
    for p in sorted((RAW / "lotteryextreme").glob("*.json.gz")):
        g = p.name[:-8]
        if g in MORE: continue
        path = SPECS[g][0]; sid, n = f"w6_open_le_{g}", len(rows); au = g[:2] == "au"
        for ym, h in json.load(gzip.open(p, "rt", encoding="utf-8")).items():
            t = re.split(r"\((\d\d)/(\d\d)/(\d{4})\)", h)
            for a, b, y, body in zip(t[1::4], t[2::4], t[3::4], t[4::4]):
                day = f"{y}-{b}-{a}" if au else f"{y}-{a}-{b}"
                u = re.search(r"(?s)<ul[^>]*displayball[^>]*>(.*?)</ul>", body)
                if day[:7] != ym or not u: continue
                w = re.split(r"<li[^>]*dbx[^>]*>", u[1]); v = [[int(x) for x in re.findall(r"<li[^>]*>\s*(\d+)", x)] for x in w]
                m = tuple(sorted(v[0])); e = base.get((g, day, m))
                if e: add(g, day, list(m), sid, bonus=v[1] if len(v) > 1 and len(v[1]) == e[1] else (), did=e[0])
                else: miss[g] = miss.get(g, 0) + 1
        source(sid, f"LotteryExtreme.com — {g} monthly results", f"https://www.lotteryextreme.com/{path}", p, LE, len(rows) - n)
    for g, (path, _) in MORE.items():      # cada página pone la fecha en un sitio: vale la que, con esos números, ya estaba en la base
        p = RAW / f"lotteryextreme/{g}.json.gz"; sid, n, sin = f"w6_open_le_{g.replace('@', '_')}", len(rows), 0; g = g.split("@")[0]
        for ym, h in json.load(gzip.open(p, "rt", encoding="utf-8")).items():
            dates = [(m.start(), f"{m[1]}-{m[2]}-{m[3]}" if m[1] else f"{m[6]}-{m[4]}-{m[5]}" if g[:2] == "us" else f"{m[6]}-{m[5]}-{m[4]}") for m in DATE.finditer(h)]
            for u in re.finditer(r"(?s)<ul[^>]*displayball[^>]*>(.*?)</ul>", h):
                v = [[int(x) for x in re.findall(r"<li[^>]*>\s*(\d+)", x)] for x in re.split(r"<li[^>]*dbx[^>]*>", u[1])]
                near = sorted({x for q, x in dates if abs(q - u.start()) < 2500}, key=lambda x: min(abs(q - u.start()) for q, y in dates if y == x))
                hit = next(((x, k, e) for x in near for k in (len(v[0]), 5, 6) if (e := base.get((g, x, tuple(sorted(v[0][:k])))))), None)
                if hit: add(g, hit[0], sorted(v[0][:hit[1]]), sid, bonus=(b if len(b := v[0][hit[1]:] + [y for z in v[1:] for y in z]) == hit[2][1] else ()), did=hit[2][0])
                else: sin += 1
        print(g, "con pareja", len(rows) - n, "sin", sin)
        source(sid, f"LotteryExtreme.com — {g} monthly results", f"https://www.lotteryextreme.com/{path}", p, LE, len(rows) - n)
    for g, f in VN.items():
        p = RAW / f"{f}.jsonl"; sid, n, sin = f"w6_open_vietvudanh_{f}", len(rows), 0
        for x in map(json.loads, p.read_text().splitlines()):
            m, b = sorted(x["result"][:6]), x["result"][6:]; e = base.get((g, x["date"], tuple(m)))
            if e: add(g, x["date"], m, sid, bonus=b if len(b) == e[1] else (), did=e[0])
            else: sin += 1
        print(g, "con pareja", len(rows) - n, "sin", sin)
        source(sid, f"GitHub vietvudanh/vietlott-data — {f}", f"https://raw.githubusercontent.com/vietvudanh/vietlott-data/main/data/{f}.jsonl", p, "open_license: MIT License declared in repository https://github.com/vietvudanh/vietlott-data", len(rows) - n)
    print("LotteryExtreme, sin pareja en la base:", miss)
    # solo se quiere otra fuente para sorteos que ya están: lo que no coincide con ninguno se deja
    ids = {e[0] for e in base.values()}; b4 = len(rows)
    rows[:] = [r for r in rows if r["draw_id"] in ids or (r["game_id"], r["draw_date"], tuple(sorted(json.loads(r["main_numbers"])))) in base]
    print("sin pareja, fuera:", b4 - len(rows))
    OUT.mkdir(parents=True, exist_ok=True); d = pd.DataFrame(rows).reindex(columns=SCHEMAS["draws"])
    d.to_parquet(OUT / "draws.parquet", index=False); pd.DataFrame(man)[SCHEMAS["sources_manifest"]].to_csv(OUT / "sources_manifest.csv", index=False)
    pd.DataFrame([[h, "silent_or_unclear", q, u] for h, q, u in [("3-digit-lottery.com", FREE, "https://3-digit-lottery.com/excel-downloads/"), ("4-digit-lottery.com", FREE, "https://4-digit-lottery.com/excel-downloads/"),
        ("lottery-winners-numbers.com", FREE, "https://lottery-winners-numbers.com/excel-downloads/"), ("www.expertlotto.com", NONE, "https://www.expertlotto.com/en/features/lotteries.htm"), ("www.silop.it", SILOP, "https://www.silop.it/")]],
        columns=["host", "class", "quote", "terms_url"]).to_csv(OUT / "rights.csv", index=False)
    print(d.groupby(["game_id", "source_id"]).draw_date.agg(["size", "min", "max"]).to_string())
if __name__ == "__main__": main()
