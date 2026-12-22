#!/usr/bin/env python3
"""Module 4: Czechia (Sportka 1994-2026), Peru (Tinka/Kabala/Gana Diario), Spain (BonoLoto/Primitiva), UK (Set For Life/Thunderball), US State Flagships (FL/CA/NY/TX).

Downloads and caches strictly inside data/raw/agent_w4_winner_counts_and_jackpots_surge/:
  1. Czechia: cz_sportka (sportkasazka.cz, 1994-2026, BOTH 1. tah & 2. tah = 7,694 draws!)
  2. Peru: pe_la_tinka, pe_kabala, pe_gana_diario (tinkaresultados.com sitemap — 2,371 draws!)
  3. Spain: es_bonoloto (2005-2026) & es_la_primitiva (2005-2012) via combinacionganadora.com
  4. UK: gb_set_for_life (2019-2026) & gb_thunderball (2015-2026) via lottery.co.uk
  5. USA: us_fl_lotto, us_ca_superlotto_plus, us_ny_lotto, us_lotto_texas (2015-2026) via lottery.net
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import duckdb
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_DB, DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w4_winner_counts_and_jackpots_surge"
RAW_DIR = DATA_RAW / AGENT_SLUG
RAW_DIR.mkdir(parents=True, exist_ok=True)

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)


def make_session(pool_size: int = 16) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    adapter = HTTPAdapter(pool_connections=pool_size, pool_maxsize=pool_size)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


def load_db_dates(game_id: str, min_year: int = 1900, max_year: int = 2030) -> list[str]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    rows = con.execute(
        "SELECT DISTINCT draw_date FROM draws WHERE game_id = ? AND draw_year BETWEEN ? AND ? ORDER BY draw_date",
        [game_id, min_year, max_year],
    ).fetchall()
    con.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# 1. CZECHIA SPORTKA (sportkasazka.cz 1994-2026 — BOTH 1. tah & 2. tah!)
# ---------------------------------------------------------------------------
def fetch_cz_sportka() -> dict[str, Any]:
    rel = "cz/cz_sportka_1994_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] cz_sportka -> {rel}", flush=True)
    else:
        dates = load_db_dates("cz_sportka", 1994, 2026)
        s = make_session(16)
        t0 = time.time()
        print(f"  [CZ] Fetching sportkasazka.cz for {len(dates):,} draw dates (1994-2026, 2 tahs each)...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            u = f"https://www.sportkasazka.cz/vysledky-{dt_iso}/"
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and "Pořadí" in r.text:
                        soup = BeautifulSoup(r.text, "html.parser")
                        spans = [
                            el.get_text(strip=True)
                            for el in soup.find_all("span")
                            if el.get_text(strip=True).isdigit()
                            and 1 <= int(el.get_text(strip=True)) <= 49
                            and not el.find("span")
                        ]
                        tbls = []
                        for t in soup.select("table")[:2]:
                            rows = []
                            for tr in t.select("tr"):
                                cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                                if cs:
                                    rows.append(cs)
                            tbls.append(rows)
                        # Extract advertised jackpot text if present
                        body = soup.get_text(" ", strip=True)
                        jp_m = re.findall(r"JACKPOT\s+[12]\.\s*pořadí:\s*([\d\s]+Kč)", body)
                        return {
                            "draw_date": dt_iso,
                            "balls_14": spans[:14],
                            "tables": tbls,
                            "jackpots_txt": jp_m[:2],
                        }
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] cz_sportka: {len(records):,}/{len(dates):,} dates in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_cz_sportka",
        "rel_path": rel,
        "url": "https://www.sportkasazka.cz/",
        "title": "Czechia Sportka 6/49 Complete 1. tah & 2. tah Prize Breakdowns 1994-2026 (sportkasazka.cz)",
        "license_or_terms": "Official Public Draw Results (Sazka/Allwyn CZ draw facts via sportkasazka.cz archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete per-draw 1. tah and 2. tah prize tables (Pořadí I, 6 matches) and CZK payouts/jackpots 1994-2026.",
    }


# ---------------------------------------------------------------------------
# 2. PERU (tinkaresultados.com — La Tinka, Kabala, Gana Diario)
# ---------------------------------------------------------------------------
def fetch_pe_tinka_all() -> dict[str, Any]:
    rel = "pe/pe_tinkaresultados_all.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] pe_all -> {rel}", flush=True)
    else:
        s = make_session(16)
        r_sm = s.get("https://www.tinkaresultados.com/sitemap.xml", timeout=20)
        locs = re.findall(r"<loc>(.*?)</loc>", r_sm.text)
        targets: list[tuple[str, str]] = []
        for u in locs:
            if "/sorteos-historicos/jugada-" in u:
                targets.append(("pe_la_tinka", u))
            elif "/kabala/resultados-anteriores/" in u:
                targets.append(("pe_kabala", u))
            elif "/gana-diario/resultados-anteriores/" in u:
                targets.append(("pe_gana_diario", u))
        print(f"  [PE] Fetching {len(targets):,} Peru draw pages from tinkaresultados.com sitemap...", flush=True)
        t0 = time.time()

        def fetch_one(item: tuple[str, str]) -> dict[str, Any] | None:
            gid, u = item
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and len(r.content) > 2000:
                        soup = BeautifulSoup(r.text, "html.parser")
                        h1 = soup.select_one("h1, h2")
                        txt = soup.get_text(" | ", strip=True)
                        dt_m = re.search(r"\d{1,2}/\d{1,2}/\d{4}|\d{1,2}\s+de\s+[a-záéíóú]+\s+de\s+\d{4}", txt, re.I)
                        balls = [
                            el.get_text(strip=True)
                            for el in soup.select(".bolilla, .bola, .ball, span.num, div.bolillas span, ul.bolillas li")
                            if el.get_text(strip=True).isdigit()
                        ]
                        tbls = []
                        for t in soup.select("table")[:2]:
                            rows = [[td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])] for tr in t.select("tr")]
                            if rows:
                                tbls.append(rows)
                        return {
                            "game_id": gid,
                            "url": u,
                            "h1": h1.get_text(strip=True) if h1 else "",
                            "date_text": dt_m.group(0) if dt_m else "",
                            "balls": balls[:14],
                            "tables": tbls,
                        }
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for item in ex.map(fetch_one, targets):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] pe_all: {len(records):,}/{len(targets):,} pages in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_pe_tinkaresultados",
        "rel_path": rel,
        "url": "https://www.tinkaresultados.com/sitemap.xml",
        "title": "Peru La Tinka, Kabala & Gana Diario Complete Prize Breakdowns 2018-2026 (tinkaresultados.com)",
        "license_or_terms": "Official Public Draw Results (La Tinka S.A. draw facts via tinkaresultados.com archive)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete per-draw winner counts (0 and >=1) and PEN jackpots for La Tinka, Kabala, and Gana Diario.",
    }


# ---------------------------------------------------------------------------
# 3. SPAIN BONOLOTO (2005-2026) & PRE-2012 LA PRIMITIVA (2005-2012)
# ---------------------------------------------------------------------------
def fetch_es_combinacion(game_id: str, slug: str, min_yr: int, max_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_id, min_yr, max_yr)
        s = make_session(16)
        t0 = time.time()
        print(f"  [ES] Fetching combinacionganadora.com/{slug} for {len(dates):,} dates ({min_yr}-{max_yr})...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            u = f"https://www.combinacionganadora.com/{slug}/resultados/{dt_iso}/"
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and "Acertantes" in r.text:
                        soup = BeautifulSoup(r.text, "html.parser")
                        balls: list[str] = []
                        for ul in soup.find_all("ul"):
                            ds = [li.get_text(strip=True) for li in ul.find_all("li") if li.get_text(strip=True).isdigit()]
                            if 6 <= len(ds) <= 9:
                                balls = ds
                                break
                        tiers = []
                        for t in soup.find_all("table"):
                            if "Acertantes" in t.get_text():
                                tiers = [[td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])] for tr in t.select("tr")]
                                break
                        return {"draw_date": dt_iso, "balls": balls, "tiers": tiers[:8]}
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game_id": game_id, "slug": slug, "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] {game_id:18s}: {len(records):,}/{len(dates):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://www.combinacionganadora.com/{slug}/",
        "title": title,
        "license_or_terms": "Official Public Draw Results (SELAE Spain draw facts via combinacionganadora.com)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Per-draw SELAE escrutinio (Acertantes & EUR prizes) for {game_id} ({min_yr}-{max_yr}).",
    }


# ---------------------------------------------------------------------------
# 4. UK SET FOR LIFE (2019-2026) & THUNDERBALL (2015-2026) via lottery.co.uk
# ---------------------------------------------------------------------------
def fetch_uk_lottery_couk(game_id: str, slug: str, min_yr: int, max_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_id, min_yr, max_yr)
        s = make_session(12)
        t0 = time.time()
        print(f"  [UK] Fetching lottery.co.uk/{slug} for {len(dates):,} dates ({min_yr}-{max_yr})...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            dd = f"{dt_iso[8:10]}-{dt_iso[5:7]}-{dt_iso[0:4]}"
            u = f"https://www.lottery.co.uk/{slug}/results-{dd}"
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and "Winners" in r.text:
                        soup = BeautifulSoup(r.text, "html.parser")
                        balls = [el.get_text(strip=True) for el in soup.select(".result, .ball, li.ball, .resultBall") if el.get_text(strip=True).isdigit()]
                        tiers = []
                        for t in soup.find_all("table"):
                            if "Match 5" in t.get_text():
                                tiers = [[td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])] for tr in t.select("tr")]
                                break
                        return {"draw_date": dt_iso, "balls": balls[:12], "tiers": tiers[:8]}
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game_id": game_id, "slug": slug, "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] {game_id:18s}: {len(records):,}/{len(dates):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://www.lottery.co.uk/{slug}/results/archive-{min_yr}..archive-{max_yr}",
        "title": title,
        "license_or_terms": "Official Public Draw Results (UK National Lottery facts via lottery.co.uk)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Per-draw prize breakdowns with exact top-tier winner counts for {game_id} ({min_yr}-{max_yr}).",
    }


# ---------------------------------------------------------------------------
# 5. US STATE FLAGSHIPS (FL Lotto, CA SuperLotto Plus, NY Lotto, Lotto Texas) via lottery.net
# ---------------------------------------------------------------------------
def fetch_us_lottonet(game_id: str, path_slug: str, min_yr: int, max_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_id, min_yr, max_yr)
        s = make_session(12)
        t0 = time.time()
        print(f"  [US] Fetching lottery.net/{path_slug} for {len(dates):,} dates ({min_yr}-{max_yr})...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            mmddyyyy = f"{dt_iso[5:7]}-{dt_iso[8:10]}-{dt_iso[0:4]}"
            u = f"https://www.lottery.net/{path_slug}/numbers/{mmddyyyy}"
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and "Winners" in r.text:
                        soup = BeautifulSoup(r.text, "html.parser")
                        balls = [el.get_text(strip=True) for el in soup.select(".ball, li.ball, ul.results li") if el.get_text(strip=True).isdigit()]
                        tiers = []
                        for t in soup.find_all("table"):
                            if "Winners" in t.get_text() and ("Match " in t.get_text() or "Numbers Matched" in t.get_text()):
                                tiers = [[td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])] for tr in t.select("tr")]
                                break
                        return {"draw_date": dt_iso, "balls": balls[:12], "tiers": tiers[:8]}
                    if r.status_code == 404:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game_id": game_id, "path_slug": path_slug, "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] {game_id:22s}: {len(records):,}/{len(dates):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://www.lottery.net/{path_slug}/numbers",
        "title": title,
        "license_or_terms": "Official Public Draw Results (US State Lottery facts via lottery.net)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Per-draw Match-all winner counts and USD jackpots for {game_id} ({min_yr}-{max_yr}).",
    }


def main() -> None:
    print("=== Module 4: Czechia, Peru, Spain, UK & US State Flagships ===", flush=True)
    manifest: list[dict[str, Any]] = []

    manifest.append(fetch_cz_sportka())
    manifest.append(fetch_pe_tinka_all())
    manifest.append(fetch_es_combinacion(
        "es_la_primitiva", "primitiva", 2005, 2012, "es/es_primitiva_2005_2012_cg.json.gz",
        f"{AGENT_SLUG}_es_primitiva_cg",
        "Spain La Primitiva Pre-2012 Prize Breakdowns 2005-2012 (combinacionganadora.com)",
    ))
    manifest.append(fetch_es_combinacion(
        "es_bonoloto", "bonoloto", 2005, 2026, "es/es_bonoloto_2005_2026_cg.json.gz",
        f"{AGENT_SLUG}_es_bonoloto_cg",
        "Spain BonoLoto Complete Prize Breakdowns 2005-2026 (combinacionganadora.com)",
    ))
    manifest.append(fetch_uk_lottery_couk(
        "gb_set_for_life", "set-for-life", 2019, 2026, "gb/gb_set_for_life_2019_2026.json.gz",
        f"{AGENT_SLUG}_gb_set_for_life",
        "UK National Lottery Set For Life Prize Breakdowns 2019-2026 (lottery.co.uk)",
    ))
    manifest.append(fetch_uk_lottery_couk(
        "gb_thunderball", "thunderball", 2015, 2026, "gb/gb_thunderball_2015_2026.json.gz",
        f"{AGENT_SLUG}_gb_thunderball",
        "UK National Lottery Thunderball Prize Breakdowns 2015-2026 (lottery.co.uk)",
    ))
    manifest.append(fetch_us_lottonet(
        "us_fl_lotto", "florida/lotto", 2015, 2026, "us/us_fl_lotto_2015_2026.json.gz",
        f"{AGENT_SLUG}_us_fl_lotto",
        "USA Florida Lotto Prize Breakdowns 2015-2026 (lottery.net)",
    ))
    manifest.append(fetch_us_lottonet(
        "us_ca_superlotto_plus", "california/superlotto-plus", 2015, 2026, "us/us_ca_superlotto_2015_2026.json.gz",
        f"{AGENT_SLUG}_us_ca_superlotto",
        "USA California SuperLotto Plus Prize Breakdowns 2015-2026 (lottery.net)",
    ))
    manifest.append(fetch_us_lottonet(
        "us_ny_lotto", "new-york/lotto", 2015, 2026, "us/us_ny_lotto_2015_2026.json.gz",
        f"{AGENT_SLUG}_us_ny_lotto",
        "USA New York Lotto Prize Breakdowns 2015-2026 (lottery.net)",
    ))
    manifest.append(fetch_us_lottonet(
        "us_lotto_texas", "texas/lotto", 2015, 2026, "us/us_lotto_texas_2015_2026.json.gz",
        f"{AGENT_SLUG}_us_lotto_texas",
        "USA Lotto Texas Prize Breakdowns 2015-2026 (lottery.net)",
    ))

    final_manifest = []
    for e in manifest:
        p = RAW_DIR / e["rel_path"]
        if p.exists():
            final_manifest.append({
                **e,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "file_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "accessed_at": utc_now_iso(),
            })
    meta_path = RAW_DIR / "_meta_m4.json"
    meta_path.write_text(json.dumps(final_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nModule 4 complete: {len(final_manifest)} artifacts ({sum(x['file_bytes'] for x in final_manifest)/1e6:.2f} MB) -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
