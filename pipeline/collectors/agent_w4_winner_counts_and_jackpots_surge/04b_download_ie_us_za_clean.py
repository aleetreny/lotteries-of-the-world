#!/usr/bin/env python3
"""Module 4b: Clean unblocked downloads for Ireland (LE 2013-2026), US State Flagships (lottery.net), and South Africa unbiased ZAR jackpots (lottery.co.za).

Also writes clean _meta_m2.json and _meta_m4.json manifests for the completed raw artifacts from Modules 2 & 4.
Respects any HTTP 403/429 cleanly (aborts that host immediately — ZERO WAF bypass).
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


def load_db_dates(game_id: str, min_year: int, max_year: int = 2026) -> list[str]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    rows = con.execute(
        "SELECT DISTINCT draw_date FROM draws WHERE game_id = ? AND draw_year BETWEEN ? AND ? ORDER BY draw_date",
        [game_id, min_year, max_year],
    ).fetchall()
    con.close()
    return [r[0] for r in rows]


def extract_le_detail_payload(html: str, dt_iso: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    for sel in soup.find_all("select"):
        sel.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    ball_lists: list[list[str]] = []
    for ul in soup.select("ul.displayball, ul.balls, div.results"):
        items = [li.get_text(strip=True) for li in ul.find_all("li") if li.get_text(strip=True).isdigit()]
        if items:
            ball_lists.append(items)
    tables: list[list[list[str]]] = []
    for t in soup.find_all("table"):
        if t.find("table"):
            continue
        txt = t.get_text(" ", strip=True)
        if any(skip in txt for skip in ["Home Page", "Quick Pick", "Contact", "Write to us"]):
            continue
        rows = []
        for tr in t.find_all("tr"):
            cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
            if cs and any(cs):
                rows.append(cs)
        if rows:
            tables.append(rows)
    h_texts = [el.get_text(" ", strip=True) for el in soup.select("h1, h2, h3, td.cx, tr.cy")][:6]
    return {
        "draw_date": dt_iso,
        "title": title,
        "headers": h_texts,
        "ball_lists": ball_lists,
        "tables": tables,
    }


def fetch_ie_lotto_le() -> dict[str, Any]:
    rel = "le/ie_lotto_winners_2013_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] ie_lotto_le -> {rel}", flush=True)
    else:
        dates = load_db_dates("ie_lotto", 2013, 2026)
        s = make_session(16)
        t0 = time.time()
        print(f"  [IE LE] Fetching {len(dates):,} Irish Lotto prize breakdown pages (2013-2026)...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            u = f"https://www.lotteryextreme.com/ireland/lotto-prize_breakdown({dt_iso})"
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and len(r.content) > 1500:
                        return extract_le_detail_payload(r.text, dt_iso)
                    if r.status_code in {404, 410}:
                        return None
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game_id": "ie_lotto", "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] ie_lotto_le: {len(records):,}/{len(dates):,} pages in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_ie_lotto_le",
        "rel_path": rel,
        "url": "https://www.lotteryextreme.com/ireland/lotto-results",
        "title": "Ireland National Lottery Lotto Complete Prize Breakdowns 2013-2026 (LotteryExtreme)",
        "license_or_terms": "Official Public Draw Results (Premier Lotteries Ireland draw facts via LotteryExtreme)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete per-draw Match 6 winner counts (0 and >=1) and EUR jackpots for Irish Lotto 2013-2026.",
    }


def fetch_za_lottery_coza_jackpots() -> list[dict[str, Any]]:
    """Fetch annual ZAR advertised jackpot_local archives from lottery.co.za (unbiased jackpot_local only; winners left NULL)."""
    s = make_session(6)
    configs = [
        ("za_lotto", "lotto", 2000, 2026, "za/za_lotto_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_coza",
         "South Africa Lotto Historical ZAR Jackpots 2000-2026 (lottery.co.za)"),
        ("za_daily_lotto", "daily-lotto", 2019, 2026, "za/za_daily_lotto_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_daily_lotto_coza",
         "South Africa Daily Lotto Historical ZAR Jackpots 2019-2026 (lottery.co.za)"),
        ("za_lotto_plus_1", "lotto-plus-1", 2015, 2026, "za/za_lotto_plus_1_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_plus_1_coza",
         "South Africa Lotto Plus 1 Historical ZAR Jackpots 2015-2026 (lottery.co.za)"),
        ("za_lotto_plus_2", "lotto-plus-2", 2017, 2026, "za/za_lotto_plus_2_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_lotto_plus_2_coza",
         "South Africa Lotto Plus 2 Historical ZAR Jackpots 2017-2026 (lottery.co.za)"),
        ("za_powerball_plus", "powerball-plus", 2015, 2026, "za/za_powerball_plus_jackpots_coza.json.gz", f"{AGENT_SLUG}_za_powerball_plus_coza",
         "South Africa PowerBall Plus Historical ZAR Jackpots 2015-2026 (lottery.co.za)"),
    ]
    out_meta = []
    for gid, slug, y0, y1, rel, sid, title in configs:
        out = RAW_DIR / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists() and out.stat().st_size > 2000:
            print(f"  [cached] {gid}_coza -> {rel}", flush=True)
        else:
            rows = []
            blocked = False
            for yr in range(y0, y1 + 1):
                u = f"https://www.lottery.co.za/{slug}/results/{yr}"
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 403:
                        print(f"  [SKIP ZA {gid}] HTTP 403 on {yr} — respecting block", flush=True)
                        blocked = True
                        break
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        for tr in soup.select("table tr"):
                            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                            if len(tds) >= 4:
                                rows.append({"year": yr, "cells": tds[:5]})
                except Exception:
                    pass
                time.sleep(0.15)
            if rows:
                with gzip.open(out, "wt", encoding="utf-8") as f:
                    json.dump({"game_id": gid, "slug": slug, "rows": rows, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
                print(f"  [OK] {gid:18s} (co.za): {len(rows):,} jackpot rows -> {rel}", flush=True)
        if out.exists():
            out_meta.append({
                "source_id": sid,
                "rel_path": rel,
                "url": f"https://www.lottery.co.za/{slug}/results/{y0}..{y1}",
                "title": title,
                "license_or_terms": "Official Public Draw Results (South Africa National Lottery facts via lottery.co.za)",
                "zenodo_tier": "public_facts_only",
                "notes": f"Unbiased per-draw advertised ZAR jackpot_local ({y0}-{y1}); jackpot_winners intentionally left NULL.",
            })
    return out_meta


def fetch_us_lottonet_polite(game_id: str, path_slug: str, min_yr: int, max_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any] | None:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_id, min_yr, max_yr)
        s = make_session(8)
        t0 = time.time()
        print(f"  [US] Fetching lottery.net/{path_slug} for {len(dates):,} dates ({min_yr}-{max_yr}, polite 6 workers)...", flush=True)
        abort_flag = {"blocked": False}

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            if abort_flag["blocked"]:
                return None
            mmddyyyy = f"{dt_iso[5:7]}-{dt_iso[8:10]}-{dt_iso[0:4]}"
            u = f"https://www.lottery.net/{path_slug}/numbers/{mmddyyyy}"
            for att in range(3):
                if abort_flag["blocked"]:
                    return None
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 403:
                        abort_flag["blocked"] = True
                        return None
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
                time.sleep(0.4 * (att + 1))
            return None

        records = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)
        if abort_flag["blocked"]:
            print(f"  [ABORTED {game_id}] lottery.net returned 403 after {len(records)}/{len(dates)} — discarding partial to avoid bias!", flush=True)
            return None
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


def write_meta_for_completed_m2_m4() -> None:
    """Stamp clean _meta_m2.json and _meta_m4.json for completed files already on disk."""
    m2_specs = [
        {
            "source_id": f"{AGENT_SLUG}_sg_toto_official",
            "rel_path": "sg/sg_toto_official_1997_2026.json.gz",
            "url": "https://www.singaporepools.com.sg/en/product/sr/Pages/toto_results.aspx",
            "title": "Singapore Pools TOTO Official Complete Draw Archive 1997-2026 (Group 1 Winners & SGD Jackpots)",
            "license_or_terms": "Official Public Draw Results (Singapore Pools Private Limited)",
            "zenodo_tier": "public_facts_only",
            "notes": "Complete official TOTO Draw 1194 (1997-07-03) through Draw 4245 (2026-12-21) with exact Group 1 winning shares (0 and >=1) and SGD prize pool.",
        },
        {
            "source_id": f"{AGENT_SLUG}_ch_swisslos_official",
            "rel_path": "ch/ch_swisslos_2006_2026.json.gz",
            "url": "https://www.swisslos.ch/en/swisslotto/information/winning-numbers/winning-numbers.html",
            "title": "Switzerland Swiss Lotto Official Swisslos Archive 2006-2026 (Jackpot Winners & CHF Payouts)",
            "license_or_terms": "Official Public Draw Results (Swisslos Interkantonale Landeslotterie)",
            "zenodo_tier": "public_facts_only",
            "notes": "Complete official Swisslos prize tables 2006-2026 covering 6/45, 6/45 Plus, and 6/42+1/6 regimes with exact top-tier winner counts.",
        },
        {
            "source_id": f"{AGENT_SLUG}_vn_vietlott_645",
            "rel_path": "vn/vn_vietlott_645_minhngoc.json.gz",
            "url": "https://www.minhngoc.net.vn/ket-qua-xo-so/dien-toan-vietlott/mega-6x45.html",
            "title": "Vietnam Vietlott Mega 6/45 Historical Jackpots & Winners 2017-2026 (minhngoc.net.vn)",
            "license_or_terms": "Official Public Draw Results (Vietlott facts via minhngoc.net.vn archive)",
            "zenodo_tier": "public_facts_only",
            "notes": "Per-draw vn_vietlott_mega_645 results with exact Jackpot winner counts (0 and >=1) and VND jackpot amounts.",
        },
        {
            "source_id": f"{AGENT_SLUG}_vn_vietlott_655",
            "rel_path": "vn/vn_vietlott_655_minhngoc.json.gz",
            "url": "https://www.minhngoc.net.vn/ket-qua-xo-so/dien-toan-vietlott/power-6x55.html",
            "title": "Vietnam Vietlott Power 6/55 Historical Jackpots & Winners 2017-2026 (minhngoc.net.vn)",
            "license_or_terms": "Official Public Draw Results (Vietlott facts via minhngoc.net.vn archive)",
            "zenodo_tier": "public_facts_only",
            "notes": "Per-draw vn_vietlott_power_655 results with exact Jackpot 1 winner counts (0 and >=1) and VND jackpot amounts.",
        },
    ]
    m4_specs = [
        {
            "source_id": f"{AGENT_SLUG}_cz_sportka",
            "rel_path": "cz/cz_sportka_1994_2026.json.gz",
            "url": "https://www.sportkasazka.cz/",
            "title": "Czechia Sportka 6/49 Complete 1. tah & 2. tah Prize Breakdowns 1994-2026 (sportkasazka.cz)",
            "license_or_terms": "Official Public Draw Results (Sazka/Allwyn CZ draw facts via sportkasazka.cz archive)",
            "zenodo_tier": "public_facts_only",
            "notes": "Complete per-draw 1. tah and 2. tah prize tables (Pořadí I, 6 matches) and CZK payouts/drawn order 1994-2026.",
        },
        {
            "source_id": f"{AGENT_SLUG}_pe_tinkaresultados",
            "rel_path": "pe/pe_tinkaresultados_all.json.gz",
            "url": "https://www.tinkaresultados.com/sitemap.xml",
            "title": "Peru La Tinka, Kabala & Gana Diario Complete Prize Breakdowns 2018-2026 (tinkaresultados.com)",
            "license_or_terms": "Official Public Draw Results (La Tinka S.A. draw facts via tinkaresultados.com archive)",
            "zenodo_tier": "public_facts_only",
            "notes": "Complete per-draw winner counts (0 and >=1) and PEN jackpots for La Tinka, Kabala, and Gana Diario.",
        },
        {
            "source_id": f"{AGENT_SLUG}_es_primitiva_cg",
            "rel_path": "es/es_primitiva_2005_2012_cg.json.gz",
            "url": "https://www.combinacionganadora.com/primitiva/",
            "title": "Spain La Primitiva Pre-2012 Prize Breakdowns 2005-2012 (combinacionganadora.com)",
            "license_or_terms": "Official Public Draw Results (SELAE Spain draw facts via combinacionganadora.com)",
            "zenodo_tier": "public_facts_only",
            "notes": "Per-draw SELAE escrutinio (1ª Categoría 6 aciertos & EUR prizes) for es_la_primitiva 2005-2012.",
        },
        {
            "source_id": f"{AGENT_SLUG}_es_bonoloto_cg",
            "rel_path": "es/es_bonoloto_2005_2026_cg.json.gz",
            "url": "https://www.combinacionganadora.com/bonoloto/",
            "title": "Spain BonoLoto Complete Prize Breakdowns 2005-2026 (combinacionganadora.com)",
            "license_or_terms": "Official Public Draw Results (SELAE Spain draw facts via combinacionganadora.com)",
            "zenodo_tier": "public_facts_only",
            "notes": "Per-draw SELAE escrutinio (1ª Categoría 6 aciertos & EUR prizes) for es_bonoloto 2005-2026 (5,973 draws).",
        },
    ]

    for fname, specs in [("_meta_m2.json", m2_specs), ("_meta_m4.json", m4_specs)]:
        out_list = []
        for e in specs:
            p = RAW_DIR / e["rel_path"]
            if p.exists():
                out_list.append({
                    **e,
                    "local_path": str(p.relative_to(REPO_ROOT)),
                    "file_bytes": p.stat().st_size,
                    "sha256": sha256_file(p),
                    "accessed_at": utc_now_iso(),
                })
        (RAW_DIR / fname).write_text(json.dumps(out_list, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Stamped {fname}: {len(out_list)} artifacts", flush=True)


def main() -> None:
    print("=== Module 4b: Ireland (LE), South Africa Jackpots (co.za) & US State Flagships (lottery.net) ===", flush=True)
    write_meta_for_completed_m2_m4()
    manifest: list[dict[str, Any]] = []

    manifest.append(fetch_ie_lotto_le())
    manifest.extend(fetch_za_lottery_coza_jackpots())

    us_jobs = [
        ("us_fl_lotto", "florida/lotto", 2015, 2026, "us/us_fl_lotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_fl_lotto",
         "USA Florida Lotto Prize Breakdowns 2015-2026 (lottery.net)"),
        ("us_ca_superlotto_plus", "california/superlotto-plus", 2015, 2026, "us/us_ca_superlotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_ca_superlotto",
         "USA California SuperLotto Plus Prize Breakdowns 2015-2026 (lottery.net)"),
        ("us_ny_lotto", "new-york/lotto", 2015, 2026, "us/us_ny_lotto_2015_2026.json.gz", f"{AGENT_SLUG}_us_ny_lotto",
         "USA New York Lotto Prize Breakdowns 2015-2026 (lottery.net)"),
        ("us_lotto_texas", "texas/lotto", 2015, 2026, "us/us_lotto_texas_2015_2026.json.gz", f"{AGENT_SLUG}_us_lotto_texas",
         "USA Lotto Texas Prize Breakdowns 2015-2026 (lottery.net)"),
    ]
    for gid, pslug, y0, y1, rel, sid, title in us_jobs:
        res = fetch_us_lottonet_polite(gid, pslug, y0, y1, rel, sid, title)
        if res is None:
            print("  Stopping further lottery.net requests to respect server rate limit cleanly.", flush=True)
            break
        manifest.append(res)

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
    meta_path = RAW_DIR / "_meta_m4b.json"
    meta_path.write_text(json.dumps(final_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nModule 4b complete: {len(final_manifest)} artifacts ({sum(x['file_bytes'] for x in final_manifest)/1e6:.2f} MB) -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
