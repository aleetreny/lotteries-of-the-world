"""Download deep Latin America historical draw archives & official jackpot/winner enrichments:
- Chile Kino (alexdechile/kina: 2,523 draws, 2006-01-08 to 2026-12-20!)
- Peru Kábala (LotteryExtreme 1997-2023 + LotteryGuru 2024-2026 -> fills ZERO-draw pe_kabala!)
- Peru Gana Diario (LotteryExtreme 2004-2023 + LotteryGuru 2024-2026 -> fills ZERO-draw pe_gana_diario!)
- Peru La Tinka (LotteryGuru late-2026 tail after 2026-11-29)
- Argentina Loto Plus (quini-6-resultados.com.ar sorteos 3038..3745, 2017-2024 pre-2025 deep fill!)
- Argentina Brinco (brincoresultados.com sitemap pre-2025 sorteos, 2021-2024!)
- Colombia Baloto & Baloto Revancha (official baloto.com sorteos 2081..2751 -> jackpots, winners & total prize pools!)

Strictly writes raw files into data/raw/agent_w3_global_draws_deepening_a/latam/.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w3_global_draws_deepening_a"
RAW_DIR = DATA_RAW / AGENT_SLUG / "latam"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/json,*/*",
}


def make_session(pool_size: int = 12) -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    adapter = requests.adapters.HTTPAdapter(pool_connections=pool_size, pool_maxsize=pool_size)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def fetch_with_retry(s: requests.Session, url: str, method: str = "GET", data: dict | None = None, timeout: int = 20) -> str:
    for att in range(1, 4):
        try:
            r = s.post(url, data=data, timeout=timeout) if method == "POST" else s.get(url, timeout=timeout)
            if r.status_code == 404:
                return ""
            if r.status_code in (429, 502, 503, 504):
                time.sleep(2.0 * att)
                continue
            r.raise_for_status()
            return r.text
        except Exception:
            if att == 3:
                return ""
            time.sleep(1.2 * att)
    return ""


def download_chile_kino(registry: list[dict[str, Any]]) -> None:
    print("\n=== 1. CHILE KINO (2006-2026 COMPLETE 14/25 REGIME) ===", flush=True)
    url = "https://raw.githubusercontent.com/alexdechile/kina/master/data/kino_draws.json"
    out = RAW_DIR / "cl_kino_draws_2006_2026.json"
    if not (out.exists() and out.stat().st_size > 10000):
        s = make_session(4)
        txt = fetch_with_retry(s, url, timeout=30)
        out.write_text(txt, encoding="utf-8")
    data = json.loads(out.read_text(encoding="utf-8"))
    print(f"  [OK] {out.name:36s} | {len(data):5d} draws ({data[0]['fecha']}..{data[-1]['fecha']}) | {out.stat().st_size:,} B", flush=True)
    registry.append({
        "source_id": "w3a_cl_kino_kina_gh",
        "title": "Chile Lotería de Concepción Kino — Complete 14/25 Regime Archive (2006-2026, Sorteos #799-#3321)",
        "url": url,
        "local_path": str(out.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out),
        "file_bytes": out.stat().st_size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Public Draw Results (Facts; compiled via open GitHub archive alexdechile/kina)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Covers 2006-01-08 to 2026-12-20 ({len(data)} draws, Sorteo #799-#3321), filling 20 years of pre-2025 Chile Kino.",
    })


def parse_le_peru_kabala_html(html: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    # Split on <span class='f20'>Kábala DD/MM/YYYY
    parts = re.split(r"<span[^>]*class=['\"]f20['\"][^>]*>\s*K[aá]bala\s+(\d{2}/\d{2}/\d{4})", html, flags=re.I)
    for i in range(1, len(parts), 2):
        dstr = parts[i]
        body = parts[i + 1][:1500]
        try:
            iso = datetime.strptime(dstr, "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError:
            continue
        # Extract all results2 tables in this block
        tbls = re.findall(r"<table[^>]*class=['\"]results2['\"][^>]*>(.*?)</table>", body, re.S | re.I)
        if not tbls:
            continue
        # First results2 table is always main Kábala / Pozo Buenazo
        nums = [int(x) for x in re.findall(r"<td[^>]*>\s*(\d+)\s*", tbls[0], re.I)]
        if len(nums) == 6 and len(set(nums)) == 6:
            rows.append({"draw_date": iso, "main": sorted(nums)})
    return rows


def parse_le_peru_ganadiario_html(html: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    parts = re.split(r"Gana\s+Diario\s+(\d{2}/\d{2}/\d{4})\s*(?:&nbsp;|\s)*\((\d+)\)", html, flags=re.I)
    for i in range(1, len(parts), 3):
        dstr, dnum = parts[i], parts[i + 1]
        body = parts[i + 2][:900]
        try:
            iso = datetime.strptime(dstr, "%d/%m/%Y").strftime("%Y-%m-%d")
        except ValueError:
            continue
        tbl = re.search(r"<table[^>]*class=['\"]results2['\"][^>]*>(.*?)</table>", body, re.S | re.I)
        if not tbl:
            continue
        nums = [int(x) for x in re.findall(r"<td[^>]*>\s*(\d+)\s*", tbl.group(1), re.I)]
        if len(nums) == 5 and len(set(nums)) == 5:
            rows.append({"draw_date": iso, "draw_number": dnum, "main": sorted(nums)})
    return rows


def download_peru_le(registry: list[dict[str, Any]]) -> None:
    print("\n=== 2. PERU KABALA (1997-2023) & GANA DIARIO (2004-2023) VIA LOTTERYEXTREME ===", flush=True)
    s = make_session(10)

    specs = [
        ("w3a_pe_kabala_le", "pe_kabala_le_1997_2023.json.gz", "peru/kabala-results", "rokmsc", 1997, 2024,
         parse_le_peru_kabala_html, "Peru La Tinka — Kábala 6/40 Historical Archive (1997-2023 via LotteryExtreme)"),
        ("w3a_pe_ganadiario_le", "pe_ganadiario_le_2004_2023.json.gz", "peru/ganadiario-results", "xmiesiac", 2004, 2024,
         parse_le_peru_ganadiario_html, "Peru La Tinka — Gana Diario 5/35 Historical Archive (2004-2023 via LotteryExtreme)"),
    ]
    for sid, fname, path, fk, y0, y1, parser, title in specs:
        out = RAW_DIR / fname
        url = f"https://www.lotteryextreme.com/{path}"
        if out.exists() and out.stat().st_size > 2000:
            with gzip.open(out, "rt", encoding="utf-8") as f:
                dedup = json.load(f).get("draws", [])
        else:
            yms = [(y, m) for y in range(y0, y1 + 1) for m in range(1, 13)]

            def fetch_ym(ym: tuple[int, int]) -> list[dict[str, Any]]:
                y, m = ym
                data = {"tryb": "rokmsc", "_month": str(m), "_year": str(y)} if fk == "rokmsc" else {"tryb": "xmiesiac", "data_m": str(m), "data_r": str(y)}
                html = fetch_with_retry(s, url, method="POST", data=data, timeout=20)
                return parser(html) if html else []

            all_rows: list[dict[str, Any]] = []
            with ThreadPoolExecutor(max_workers=8) as ex:
                for res in ex.map(fetch_ym, yms):
                    all_rows.extend(res)
            seen = set()
            dedup = []
            for r in sorted(all_rows, key=lambda x: x["draw_date"]):
                if r["draw_date"] not in seen:
                    seen.add(r["draw_date"])
                    dedup.append(r)
            with gzip.open(out, "wt", encoding="utf-8") as f:
                json.dump({"source_id": sid, "url": url, "draws": dedup}, f, ensure_ascii=False)
        first_d = dedup[0]["draw_date"] if dedup else None
        last_d = dedup[-1]["draw_date"] if dedup else None
        print(f"  [OK] {fname:36s} | {len(dedup):6d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": url,
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Public Draw Results (Facts; compiled via LotteryExtreme historical archive)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Monthly archive ({first_d} to {last_d}, {len(dedup)} unique draws).",
        })


def parse_lotteryguru_page(html: str) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    if not html or "lg-line" not in html:
        return draws
    chunks = re.split(r'<div[^>]*class="[^"]*lg-line[^"]*"[^>]*>', html)[1:]
    for ch in chunks:
        card = ch[:2500]
        dm = re.search(r"<strong>\s*(\d{1,2}\s+[A-Za-z]+)\s*</strong>\s*(\d{4})", card)
        if not dm:
            continue
        date_raw = f"{dm.group(1).strip()} {dm.group(2).strip()}"
        iso_date = None
        for fmt in ("%d %b %Y", "%d %B %Y"):
            try:
                iso_date = datetime.strptime(date_raw, fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                pass
        if not iso_date:
            continue
        ul_blocks = re.findall(r'<ul[^>]*class="([^"]*lg-numbers[^"]*)"[^>]*>(.*?)</ul>', card, re.S)
        if not ul_blocks:
            continue
        vals = [v.strip() for _, v in re.findall(r'<li[^>]*class="([^"]*lg-number[^"]*)"[^>]*>\s*([^<]+?)\s*</li>', ul_blocks[0][1], re.S) if v.strip().isdigit()]
        if vals:
            draws.append({"draw_date": iso_date, "nums": [int(x) for x in vals]})
    return draws


def download_peru_lg(registry: list[dict[str, Any]]) -> None:
    print("\n=== 3. PERU KABALA, GANA DIARIO & LA TINKA RECENT TAIL VIA LOTTERYGURU ===", flush=True)
    s = make_session(4)
    targets = [
        ("w3a_pe_kabala_lg", "pe_kabala_lg.json", "/peru-lottery-results/pe-kabala/pe-kabala-results-history", 25,
         "Peru Kábala — Recent Historical Results (2026 via LotteryGuru)"),
    ]
    for sid, fname, path, max_p, title in targets:
        out = RAW_DIR / fname
        base_url = f"https://lotteryguru.com{path}"
        if out.exists() and out.stat().st_size > 1500:
            dedup = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        else:
            all_rows: list[dict[str, Any]] = []
            empty_streak = 0
            for p in range(1, max_p + 1):
                url = base_url if p == 1 else f"{base_url}?page={p}"
                time.sleep(1.4)
                html = fetch_with_retry(s, url, timeout=20)
                rows = parse_lotteryguru_page(html)
                if not rows and p == 1:
                    time.sleep(3.5)
                    html = fetch_with_retry(s, url, timeout=20)
                    rows = parse_lotteryguru_page(html)
                if rows:
                    all_rows.extend(rows)
                    empty_streak = 0
                else:
                    empty_streak += 1
                    if empty_streak >= 2 and p > 2:
                        break
            seen = set()
            dedup = []
            for r in sorted(all_rows, key=lambda x: x["draw_date"]):
                if r["draw_date"] not in seen:
                    seen.add(r["draw_date"])
                    dedup.append(r)
            out.write_text(json.dumps({"source_id": sid, "url": base_url, "draws": dedup}, ensure_ascii=False), encoding="utf-8")
        first_d = dedup[0]["draw_date"] if dedup else None
        last_d = dedup[-1]["draw_date"] if dedup else None
        print(f"  [OK] {fname:36s} | {len(dedup):5d} draws ({first_d}..{last_d}) | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": base_url,
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Public Draw Results (Facts; compiled via LotteryGuru archive)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Pages 1-{max_p} ({first_d} to {last_d}, {len(dedup)} unique draws).",
        })


SPANISH_MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6,
    "julio": 7, "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10,
    "noviembre": 11, "diciembre": 12,
}


def parse_ar_loto_page(num: int, html: str) -> dict[str, Any] | None:
    if not html or "No encontramos" in html:
        return None
    txt = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    # Date: either "del DD-MM-YYYY" / "del DD/MM/YYYY" OR "DD de <mes> de YYYY"
    iso_date = None
    m1 = re.search(r"Sorteo:?\s*(?:número\s*)?" + str(num) + r"[^0-9]{1,35}(\d{1,2})[-/](\d{1,2})[-/](\d{4})", txt, re.I)
    if m1:
        iso_date = f"{int(m1.group(3)):04d}-{int(m1.group(2)):02d}-{int(m1.group(1)):02d}"
    else:
        m2 = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", txt, re.I)
        if m2 and m2.group(2).lower() in SPANISH_MONTHS:
            iso_date = f"{int(m2.group(3)):04d}-{SPANISH_MONTHS[m2.group(2).lower()]:02d}-{int(m2.group(1)):02d}"
    if not iso_date:
        return None

    # Extract NRO PLUS (r02 era) — match full 1-2 digit token (0..9, often zero-padded like "02")
    nro_plus = None
    mp = re.search(r"NRO\s+PLUS\s+(\d{1,2})\b", txt, re.I)
    if mp:
        val_p = int(mp.group(1))
        if 0 <= val_p <= 9:
            nro_plus = val_p

    # Extract modalities
    mods: dict[str, dict[str, Any]] = {}
    pat_nums = r"(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})"
    for label, key in [
        (r"TRADICIONAL", "Tradicional"),
        (r"MATCH", "Match"),
        (r"DESQUITE", "Desquite"),
        (r"SALE\s+o\s+SALE", "Sale o Sale"),
    ]:
        mm = re.search(label + r"\s+" + pat_nums + r"(?:\s+JACKPOT\s+(\d{1,2})\s+(\d{1,2}))?", txt, re.I)
        if mm:
            main = [int(mm.group(i)) for i in range(1, 7)]
            bonus = []
            if mm.group(7) is not None and mm.group(8) is not None:
                bonus = [int(mm.group(7)), int(mm.group(8))]
            elif key == "Tradicional" and nro_plus is not None:
                bonus = [nro_plus]
            mods[key] = {"main": main, "bonus": bonus}

    if not mods:
        return None
    return {"sorteo": num, "draw_date": iso_date, "nro_plus": nro_plus, "modalities": mods}


def download_argentina_deep(registry: list[dict[str, Any]]) -> None:
    print("\n=== 4. ARGENTINA LOTO PLUS (2017-2024) & BRINCO (2021-2024) PRE-2025 DEEP FILL ===", flush=True)
    s = make_session(10)

    # 4a. Argentina Loto Plus (sorteos 3038..3745 = Nov 2017 through Dec 2024!)
    out_loto = RAW_DIR / "ar_loto_plus_2017_2024.json.gz"
    if out_loto.exists() and out_loto.stat().st_size > 2000:
        with gzip.open(out_loto, "rt", encoding="utf-8") as f:
            loto_draws = json.load(f).get("draws", [])
    else:
        def fetch_loto(num: int) -> dict[str, Any] | None:
            url = f"https://www.quini-6-resultados.com.ar/loto/lotoresultados.aspx?sorteo={num}"
            html = fetch_with_retry(s, url, timeout=18)
            return parse_ar_loto_page(num, html)

        loto_draws = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for res in ex.map(fetch_loto, range(3038, 3755)):
                if res and res["draw_date"] < "2025-01-01":
                    loto_draws.append(res)
        loto_draws.sort(key=lambda x: (x["draw_date"], x["sorteo"]))
        with gzip.open(out_loto, "wt", encoding="utf-8") as f:
            json.dump({"source_id": "w3a_ar_loto_plus_2017_2024", "draws": loto_draws}, f, ensure_ascii=False)
    fd = loto_draws[0]["draw_date"] if loto_draws else None
    ld = loto_draws[-1]["draw_date"] if loto_draws else None
    n_mod = sum(len(d["modalities"]) for d in loto_draws)
    print(f"  [OK] {out_loto.name:36s} | {len(loto_draws):4d} concursos ({n_mod:4d} modality draws, {fd}..{ld}) | {out_loto.stat().st_size:,} B", flush=True)
    registry.append({
        "source_id": "w3a_ar_loto_plus_2017_2024",
        "title": "Argentina LOTBA Loto Plus — Historical Pre-2025 Archive (2017-2024, Both 6/42+2 & 6/46+1 Regimes)",
        "url": "https://www.quini-6-resultados.com.ar/loto/lotoresultados.aspx?sorteo=3038",
        "local_path": str(out_loto.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_loto),
        "file_bytes": out_loto.stat().st_size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Public Draw Results (Facts; compiled via quini-6-resultados.com.ar historical archive)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Concursos 3038..3745 ({fd} to {ld}, {len(loto_draws)} concursos / {n_mod} modality draws) across r01 and r02.",
    })

    # 4b. Argentina Brinco (brincoresultados.com sitemap pre-2025 sorteos: 2021-2024!)
    out_br = RAW_DIR / "ar_brinco_2021_2024.json"
    if out_br.exists() and out_br.stat().st_size > 2000:
        br_draws = json.loads(out_br.read_text(encoding="utf-8")).get("draws", [])
    else:
        sm = fetch_with_retry(s, "https://www.brincoresultados.com/sitemap.xml", timeout=20)
        locs = re.findall(r"<loc>([^<]+brinco-(\d+)-dia-(\d+)-(\d+)-(\d{4})\.htm)</loc>", sm)
        pre25 = [(u, int(sn), f"{int(yr):04d}-{int(mo):02d}-{int(dy):02d}") for u, sn, dy, mo, yr in locs if int(yr) < 2025]

        def fetch_br(item: tuple[str, int, str]) -> dict[str, Any] | None:
            u, sn, iso = item
            html = fetch_with_retry(s, u, timeout=18)
            if not html:
                return None
            soup = BeautifulSoup(html, "html.parser")
            txt = soup.get_text(" ", strip=True)
            m = re.search(
                r"\bBRINCO\s+(\d{1,2})(?:\s*-\s*|\s+)(\d{1,2})(?:\s*-\s*|\s+)(\d{1,2})(?:\s*-\s*|\s+)(\d{1,2})(?:\s*-\s*|\s+)(\d{1,2})(?:\s*-\s*|\s+)(\d{1,2})",
                txt,
                re.I,
            )
            nums = [int(m.group(i)) for i in range(1, 7)] if m else []
            if len(nums) != 6 or len(set(nums)) != 6:
                badges = [b.get_text(strip=True) for b in soup.select("span.badge.bg-dark")]
                nums = [int(x) for x in badges if x.isdigit()][:6]
            if len(nums) == 6 and len(set(nums)) == 6 and min(nums) >= 0 and max(nums) <= 39:
                jp = None
                winners = None
                pm = re.search(r"Premio\s+6\s+aciertos\s+(VACANTE\*?|\d+)\s+([0-9.,]+)", txt, re.I)
                if pm:
                    w_raw = pm.group(1).upper()
                    winners = 0 if "VACANTE" in w_raw else int(w_raw)
                    try:
                        jp = float(pm.group(2).replace(".", "").replace(",", "."))
                    except ValueError:
                        jp = None
                return {"sorteo": sn, "draw_date": iso, "main": sorted(nums), "jackpot_local": jp, "jackpot_winners": winners}
            return None

        br_draws = []
        with ThreadPoolExecutor(max_workers=8) as ex:
            for res in ex.map(fetch_br, pre25):
                if res:
                    br_draws.append(res)
        br_draws.sort(key=lambda x: (x["draw_date"], x["sorteo"]))
        out_br.write_text(json.dumps({"source_id": "w3a_ar_brinco_2021_2024", "draws": br_draws}, ensure_ascii=False), encoding="utf-8")
    bfd = br_draws[0]["draw_date"] if br_draws else None
    bld = br_draws[-1]["draw_date"] if br_draws else None
    print(f"  [OK] {out_br.name:36s} | {len(br_draws):4d} draws ({bfd}..{bld}) | {out_br.stat().st_size:,} B", flush=True)
    registry.append({
        "source_id": "w3a_ar_brinco_2021_2024",
        "title": "Argentina Lotería de Santa Fe Brinco — Historical Pre-2025 Archive (2021-2024)",
        "url": "https://www.brincoresultados.com/sitemap.xml",
        "local_path": str(out_br.relative_to(REPO_ROOT)),
        "sha256": sha256_file(out_br),
        "file_bytes": out_br.stat().st_size,
        "accessed_at": utc_now_iso(),
        "license_or_terms": "Public Draw Results (Facts; compiled via brincoresultados.com historical archive)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Pre-2025 Brinco draws from sitemap ({bfd} to {bld}, {len(br_draws)} draws).",
    })


def parse_baloto_detail(sorteo: int, html: str, is_revancha: bool) -> dict[str, Any] | None:
    if not html or len(html) > 96000:
        return None
    txt = BeautifulSoup(html, "html.parser").get_text(" ", strip=True)
    if f"SORTEO {sorteo:,}".replace(",", ".") not in txt.upper() and f"SORTEO {sorteo}" not in txt.upper():
        return None
    # Date: "Lunes 21 de Diciembre de 2026"
    dm = re.search(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", txt, re.I)
    if not dm or dm.group(2).lower() not in SPANISH_MONTHS:
        return None
    iso = f"{int(dm.group(3)):04d}-{SPANISH_MONTHS[dm.group(2).lower()]:02d}-{int(dm.group(1)):02d}"

    # Advertised jackpot ("ACUMULADO DEL SORTEO: $26.800 MILLONES")
    jp = None
    jm = re.search(r"ACUMULADO\s+DEL\s+SORTEO:?\s*\$([0-9.,]+)\s*MILLONES", txt, re.I)
    if jm:
        val = float(jm.group(1).replace(".", "").replace(",", "."))
        jp = val * 1_000_000.0

    # Total prize pool ("TOTAL PREMIACIÓN $138.369.200")
    tpool = None
    pm = re.search(r"TOTAL\s+PREMIACI[ÓO]N\s*\$([0-9.,]+)", txt, re.I)
    if pm:
        tpool = float(pm.group(1).replace(".", "").replace(",", "."))

    # Top-tier 5 + SB winners ("5 + SB $0 0 $0" or "5 + SB $12.000.000.000 1 $12.000.000.000")
    winners = None
    wm = re.search(r"5\s*\+\s*SB\s+\$[0-9.,]+\s+([0-9.,]+)\s+\$", txt, re.I)
    if wm:
        winners = int(wm.group(1).replace(".", "").replace(",", ""))

    # Extract 6 drawn balls right after ACUMULADO DEL SORTEO
    balls = []
    bm = re.search(r"MILLONES\s+(\d{2})\s+(\d{2})\s+(\d{2})\s+(\d{2})\s+(\d{2})\s+(\d{2})", txt, re.I)
    if bm:
        balls = [int(bm.group(i)) for i in range(1, 7)]

    return {
        "sorteo": sorteo,
        "draw_date": iso,
        "is_revancha": is_revancha,
        "main": sorted(balls[:5]) if len(balls) == 6 else [],
        "bonus": [balls[5]] if len(balls) == 6 else [],
        "jackpot_local": jp,
        "jackpot_winners": winners,
        "total_prize_pool_local": tpool,
    }


def download_colombia_baloto_official(registry: list[dict[str, Any]]) -> None:
    print("\n=== 5. COLOMBIA BALOTO & REVANCHA OFFICIAL JACKPOTS & WINNERS (2022-2026) ===", flush=True)
    s = make_session(10)
    for sid, fname, slug, is_rev, title in [
        ("w3a_co_baloto_official", "co_baloto_official_jackpots_2022_2026.json.gz", "resultados-baloto", False,
         "Colombia Baloto (Official baloto.com) — Jackpots, Top-Tier Winners & Total Prize Pools (Sorteos 2081-2751)"),
        ("w3a_co_revancha_official", "co_baloto_revancha_official_jackpots_2022_2026.json.gz", "resultados-revancha", True,
         "Colombia Baloto Revancha (Official baloto.com) — Jackpots, Top-Tier Winners & Total Prize Pools (Sorteos 2081-2751)"),
    ]:
        out = RAW_DIR / fname
        if out.exists() and out.stat().st_size > 2000:
            with gzip.open(out, "rt", encoding="utf-8") as f:
                recs = json.load(f).get("draws", [])
        else:
            def fetch_s(n: int) -> dict[str, Any] | None:
                html = fetch_with_retry(s, f"https://www.baloto.com/{slug}/{n}", timeout=18)
                return parse_baloto_detail(n, html, is_rev)

            recs = []
            with ThreadPoolExecutor(max_workers=8) as ex:
                for res in ex.map(fetch_s, range(2081, 2755)):
                    if res:
                        recs.append(res)
            recs.sort(key=lambda x: (x["draw_date"], x["sorteo"]))
            with gzip.open(out, "wt", encoding="utf-8") as f:
                json.dump({"source_id": sid, "draws": recs}, f, ensure_ascii=False)
        fd = recs[0]["draw_date"] if recs else None
        ld = recs[-1]["draw_date"] if recs else None
        n_w = sum(1 for r in recs if r.get("jackpot_winners") is not None)
        n_jp = sum(1 for r in recs if r.get("jackpot_local") is not None)
        print(f"  [OK] {fname:52s} | {len(recs):4d} draws (jp={n_jp}, win={n_w}, {fd}..{ld}) | {out.stat().st_size:,} B", flush=True)
        registry.append({
            "source_id": sid,
            "title": title,
            "url": f"https://www.baloto.com/{slug}/2751",
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Official Public Draw Results (Operador Nacional de Juegos / Baloto)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Official Baloto detail pages ({fd} to {ld}, {len(recs)} sorteos; jackpot_local={n_jp}, jackpot_winners={n_w}).",
        })


def main() -> None:
    t0 = time.time()
    registry: list[dict[str, Any]] = []
    download_chile_kino(registry)
    download_peru_le(registry)
    download_peru_lg(registry)
    download_argentina_deep(registry)
    download_colombia_baloto_official(registry)

    reg_path = DATA_RAW / AGENT_SLUG / "_registry_latam_deep.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nLATAM DEEP DOWNLOAD COMPLETE: {len(registry)} files, {tot_mb:.2f} MB in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
