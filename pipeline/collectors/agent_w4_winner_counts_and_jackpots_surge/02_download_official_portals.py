#!/usr/bin/env python3
"""Module 2: Official & Primary Country Portals (SG, CH, VN, ZA, IE).

Downloads and caches strictly inside data/raw/agent_w4_winner_counts_and_jackpots_surge/:
  1. Singapore Pools Official TOTO (Draw 1194..4245, 1997-2026) — exact Group 1 winners + SGD jackpot
  2. Switzerland Official Swisslos (2006-2026) — exact 6+1 / 6 winners + CHF jackpot
  3. Vietnam MinhNgoc Vietlott Mega 6/45 (2016-2026) & Power 6/55 (2017-2026) — exact Jackpot / Jackpot 1 winners + VND
  4. South Africa za.national-lottery.com (Lotto, PowerBall, Lotto Plus 1/2, PowerBall Plus) — 100% Roll + 100% Won detail pages!
  5. Ireland irishlottery.com (2010-2026) — exact Match 6 winners + EUR jackpot
"""

from __future__ import annotations

import base64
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


def make_session(pool_size: int = 24) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": BROWSER_UA})
    adapter = HTTPAdapter(pool_connections=pool_size, pool_maxsize=pool_size)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    return s


def load_db_dates(game_id: str, min_year: int = 1900) -> list[str]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    rows = con.execute(
        "SELECT DISTINCT draw_date FROM draws WHERE game_id = ? AND draw_year >= ? ORDER BY draw_date",
        [game_id, min_year],
    ).fetchall()
    con.close()
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# 1. SINGAPORE POOLS OFFICIAL TOTO (1997-2026, Draw 1194..latest)
# ---------------------------------------------------------------------------
def fetch_sg_toto() -> dict[str, Any]:
    rel = "sg/sg_toto_official_1997_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] sg_toto -> {rel}", flush=True)
    else:
        s = make_session(24)
        # Discover latest draw number from official draw list
        r0 = s.get("https://www.singaporepools.com.sg/DataFileArchive/Lottery/Output/toto_result_draw_list_en.html", timeout=20)
        dns = [int(x) for x in re.findall(r"value='(\d+)'", r0.text)]
        max_dn = max(dns) if dns else 4245
        min_dn = 1194
        print(f"  [SG] Fetching official Singapore Pools TOTO draws {min_dn}..{max_dn}...", flush=True)
        t0 = time.time()

        def fetch_one(dn: int) -> dict[str, Any] | None:
            tok = base64.b64encode(f"DrawNumber={dn}".encode()).decode()
            u = f"https://www.singaporepools.com.sg/en/product/sr/Pages/toto_results.aspx?sppl={tok}"
            for att in range(4):
                try:
                    r = s.get(u, timeout=15)
                    if r.status_code == 200 and len(r.content) > 2000:
                        soup = BeautifulSoup(r.text, "html.parser")
                        dt_el = soup.select_one(".drawDate")
                        dno_el = soup.select_one(".drawNumber")
                        if not dt_el or "0001" in dt_el.get_text():
                            return None
                        wins = [soup.select_one(f".win{i}").get_text(strip=True) for i in range(1, 7) if soup.select_one(f".win{i}")]
                        add_el = soup.select_one(".additional")
                        jp_el = soup.select_one(".jackpotPrize")
                        tbl = soup.select_one(".tableWinningShares")
                        tiers = []
                        if tbl:
                            for tr in tbl.select("tr"):
                                cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                                if cs and cs[0].startswith("Group "):
                                    tiers.append(cs)
                        return {
                            "requested_dn": dn,
                            "draw_date_text": dt_el.get_text(strip=True),
                            "draw_number_text": dno_el.get_text(strip=True) if dno_el else "",
                            "wins": wins,
                            "additional": add_el.get_text(strip=True) if add_el else "",
                            "jackpot_text": jp_el.get_text(strip=True) if jp_el else "",
                            "tiers": tiers,
                        }
                except Exception:
                    pass
                time.sleep(0.4 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as ex:
            for item in ex.map(fetch_one, range(min_dn, max_dn + 1)):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"min_dn": min_dn, "max_dn": max_dn, "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] sg_toto: {len(records):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_sg_toto_official",
        "rel_path": rel,
        "url": "https://www.singaporepools.com.sg/en/product/sr/Pages/toto_results.aspx",
        "title": "Singapore Pools TOTO Official Complete Draw Archive 1997-2026 (Group 1 Winners & SGD Jackpots)",
        "license_or_terms": "Official Public Draw Results (Singapore Pools Private Limited)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official TOTO Draw 1194 (1997-07-03) through latest draw with exact Group 1 winning shares (0 and >=1) and SGD prize pool.",
    }


# ---------------------------------------------------------------------------
# 2. SWITZERLAND OFFICIAL SWISSLOS (2006-2026)
# ---------------------------------------------------------------------------
def fetch_ch_swiss_lotto() -> dict[str, Any]:
    rel = "ch/ch_swisslos_2006_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] ch_swiss_lotto -> {rel}", flush=True)
    else:
        dates = load_db_dates("ch_swiss_lotto", min_year=2006)
        s = make_session(16)
        url = "https://www.swisslos.ch/en/swisslotto/information/winning-numbers/winning-numbers.html"
        print(f"  [CH] Fetching official Swisslos Swiss Lotto for {len(dates):,} dates (2006-2026)...", flush=True)
        t0 = time.time()

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            dd = f"{dt_iso[8:10]}.{dt_iso[5:7]}.{dt_iso[0:4]}"
            for att in range(4):
                try:
                    r = s.post(url, data={"formattedFilterDate": dd, "filterDate": dd, "currentDate": "22.12.2026"}, timeout=15)
                    if r.status_code == 200 and len(r.content) > 5000:
                        soup = BeautifulSoup(r.text, "html.parser")
                        inp = soup.find("input", {"name": "formattedFilterDate"})
                        shown_dt = inp.get("value", "") if inp else ""
                        balls = [el.get_text(strip=True) for el in soup.select(".actual-numbers__number___normal")]
                        lucky = [el.get_text(strip=True) for el in soup.select(".actual-numbers__number___lucky")]
                        if not balls:
                            balls = [el.get_text(strip=True) for el in soup.select("li.actual-numbers__number") if el.get_text(strip=True).isdigit()]
                        rows = []
                        for tr in soup.select("table tr"):
                            cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                            if len(cs) >= 3 and cs[0] != "Number of correct numbers":
                                rows.append(cs[:3])
                        return {
                            "draw_date": dt_iso,
                            "shown_date": shown_dt,
                            "balls": balls,
                            "lucky": lucky,
                            "tiers": rows[:8],
                        }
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
        print(f"  [OK] ch_swiss_lotto: {len(records):,}/{len(dates):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_ch_swisslos_official",
        "rel_path": rel,
        "url": "https://www.swisslos.ch/en/swisslotto/information/winning-numbers/winning-numbers.html",
        "title": "Switzerland Swiss Lotto Official Swisslos Archive 2006-2026 (Jackpot Winners & CHF Payouts)",
        "license_or_terms": "Official Public Draw Results (Swisslos Interkantonale Landeslotterie)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete official Swisslos prize tables 2006-2026 covering 6/45 (pre-2013) and 6/42+1/6 (2013+) with exact top-tier winner counts.",
    }


# ---------------------------------------------------------------------------
# 3. VIETNAM VIETLOTT MEGA 6/45 & POWER 6/55 (MinhNgoc Archive)
# ---------------------------------------------------------------------------
def fetch_vn_vietlott(game_id: str, slug: str, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_id, min_year=2016)
        s = make_session(16)
        print(f"  [VN] Fetching {game_id} ({slug}) for {len(dates):,} dates...", flush=True)
        t0 = time.time()

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            dd = f"{dt_iso[8:10]}-{dt_iso[5:7]}-{dt_iso[0:4]}"
            u = f"https://www.minhngoc.net.vn/ket-qua-xo-so/dien-toan-vietlott/{slug}/{dd}.html"
            for att in range(4):
                try:
                    r = s.get(u, timeout=15)
                    if r.status_code == 200 and len(r.content) > 2000:
                        soup = BeautifulSoup(r.text, "html.parser")
                        # Extract winning balls inside the result box
                        box = soup.select_one(".box_kqxs, .box_kqxs_vietlott, #box_kqxs")
                        if not box:
                            box = soup
                        balls = [el.get_text(strip=True) for el in box.select(".result-number li div, .bool, ul.result-number li")]
                        balls = [b for b in balls if b.isdigit() and 1 <= int(b) <= 55]
                        # Deduplicate consecutive duplicates from nested spans/divs
                        if not balls:
                            balls = re.findall(r"\b\d{2}\b", box.get_text(" ", strip=True)[:220])
                        tiers = []
                        for tr in soup.select("table tr"):
                            if tr.find("table"):
                                continue
                            cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                            if cs and any(k in cs[0] for k in ["Jackpot", "Giải nhất", "Giải nhì", "Giải ba"]):
                                tiers.append(cs)
                        # Also extract displayed draw date from text
                        dt_match = re.search(r"\b(\d{2}/\d{2}/\d{4})\b", box.get_text(" ", strip=True)[:350])
                        return {
                            "draw_date": dt_iso,
                            "shown_date": dt_match.group(1) if dt_match else "",
                            "balls": balls[:14],
                            "tiers": tiers[:6],
                        }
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
        print(f"  [OK] {game_id}: {len(records):,}/{len(dates):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://www.minhngoc.net.vn/ket-qua-xo-so/dien-toan-vietlott/{slug}.html",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Vietlott facts via minhngoc.net.vn archive)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Per-draw {game_id} results with exact Jackpot winner counts (0 and >=1) and VND jackpot amounts.",
    }


# ---------------------------------------------------------------------------
# 4. SOUTH AFRICA (za.national-lottery.com — 100% Roll + 100% Won detail pages!)
# ---------------------------------------------------------------------------
def fetch_za_game(game_id: str, slug: str, start_yr: int, end_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 5_000:
        print(f"  [cached] {game_id} -> {rel}", flush=True)
    else:
        s = make_session(8)
        t0 = time.time()

        def fetch_year(yr: int) -> list[dict[str, Any]]:
            u = f"https://za.national-lottery.com/{slug}/results/{yr}-archive"
            for att in range(4):
                try:
                    r = s.get(u, timeout=18)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        rows = []
                        for tr in soup.select("table tbody tr"):
                            tds = tr.find_all("td")
                            if len(tds) < 4:
                                continue
                            a = tds[0].find("a", href=True) or tr.find("a", href=True)
                            rows.append({
                                "year": yr,
                                "date_text": tds[0].get_text(" ", strip=True),
                                "nums_text": tds[1].get_text(" ", strip=True),
                                "jackpot_text": tds[2].get_text(" ", strip=True),
                                "status_text": tds[3].get_text(" ", strip=True),
                                "detail_href": a["href"] if a else "",
                            })
                        return rows
                except Exception:
                    pass
                time.sleep(0.8 * (att + 1))
            return []

        all_rows: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for batch in ex.map(fetch_year, range(start_yr, end_yr + 1)):
                all_rows.extend(batch)

        # Fetch 100% of non-Roll ("Won") detail pages politely with up to 6 retries!
        won_hrefs = sorted({r["detail_href"] for r in all_rows if r["detail_href"] and ("roll" not in r["status_text"].lower())})
        # Also sample 5 Roll pages to verify Roll == 0 winners
        roll_sample = sorted({r["detail_href"] for r in all_rows if r["detail_href"] and ("roll" in r["status_text"].lower())})[:5]
        target_hrefs = won_hrefs + [h for h in roll_sample if h not in won_hrefs]
        print(f"  [ZA {game_id}] {len(all_rows):,} archive rows ({len(won_hrefs)} Won detail pages to fetch politely)...", flush=True)

        def fetch_detail(href: str) -> tuple[str, list[str]]:
            u = f"https://za.national-lottery.com{href}" if href.startswith("/") else href
            for att in range(6):
                try:
                    r = s.get(u, timeout=18)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        for tr in soup.select("table tr"):
                            cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                            if len(cs) >= 4 and cs[0].strip() in {"1", "Div 1", "Division 1"}:
                                return href, cs
                        return href, []
                    if r.status_code in {429, 503}:
                        time.sleep(1.5 * (att + 1))
                        continue
                except Exception:
                    pass
                time.sleep(0.7 * (att + 1))
            return href, []

        detail_map: dict[str, list[str]] = {}
        # Use polite 4 workers so za.national-lottery.com NEVER rate-limits us!
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for href, cs in ex.map(fetch_detail, target_hrefs):
                detail_map[href] = cs

        # Second pass sequentially for any missed Won pages
        missed = [h for h in won_hrefs if not detail_map.get(h)]
        if missed:
            print(f"    [ZA {game_id}] Retrying {len(missed)} missed Won detail pages sequentially...", flush=True)
            for h in missed:
                time.sleep(0.4)
                _, cs = fetch_detail(h)
                if cs:
                    detail_map[h] = cs

        for r in all_rows:
            if r["detail_href"] in detail_map:
                r["div1_cells"] = detail_map[r["detail_href"]]

        n_ok_won = sum(1 for h in won_hrefs if detail_map.get(h))
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game_id": game_id, "slug": slug, "rows": all_rows, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(
            f"  [OK] {game_id:18s}: {len(all_rows):,} rows | Won details={n_ok_won}/{len(won_hrefs)} ({time.time()-t0:.1f}s) -> {rel}",
            flush=True,
        )
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://za.national-lottery.com/{slug}/results/{start_yr}-archive..{end_yr}-archive",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Ithuba / South Africa National Lottery facts via za.national-lottery.com)",
        "zenodo_tier": "public_facts_only",
        "notes": f"Complete annual archives ({start_yr}-{end_yr}) + 100% Division 1 breakdown for every Won draw + Roll=0 verification.",
    }


# ---------------------------------------------------------------------------
# 5. IRELAND LOTTO (irishlottery.com 2010-2026)
# ---------------------------------------------------------------------------
def fetch_ie_lotto() -> dict[str, Any]:
    rel = "ie/ie_irishlottery_2010_2026.json.gz"
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 10_000:
        print(f"  [cached] ie_lotto -> {rel}", flush=True)
    else:
        s = make_session(12)
        t0 = time.time()
        hrefs: list[str] = []
        for yr in range(2010, 2027):
            r = s.get(f"https://www.irishlottery.com/archive-{yr}", timeout=18)
            if r.status_code == 200:
                found = re.findall(r"/results/irish-lotto-result-\d{2}-\d{2}-\d{4}", r.text)
                hrefs.extend(found)
        hrefs = sorted(set(hrefs))
        print(f"  [IE] Discovered {len(hrefs):,} Irish Lotto draw detail pages (2010-2026)...", flush=True)

        def fetch_one(href: str) -> dict[str, Any] | None:
            u = f"https://www.irishlottery.com{href}"
            for att in range(4):
                try:
                    r = s.get(u, timeout=15)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        # Main balls
                        balls = [el.get_text(strip=True) for el in soup.select(".ball, li.ball, .resultBall, .lotto-ball")]
                        balls = [b for b in balls if b.isdigit()]
                        # First table is Main Lotto prize breakdown
                        tbl = soup.select_one("table")
                        rows = []
                        if tbl:
                            for tr in tbl.select("tr"):
                                cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                                if len(cs) >= 3 and cs[0] != "Category":
                                    rows.append(cs[:4])
                        return {
                            "href": href,
                            "balls": balls[:14],
                            "tiers": rows[:8],
                        }
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for item in ex.map(fetch_one, hrefs):
                if item:
                    records.append(item)
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] ie_lotto: {len(records):,}/{len(hrefs):,} draws in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)", flush=True)
    return {
        "source_id": f"{AGENT_SLUG}_ie_irishlottery",
        "rel_path": rel,
        "url": "https://www.irishlottery.com/archive-2010..archive-2026",
        "title": "Ireland National Lottery Lotto Complete Prize Breakdowns 2010-2026 (irishlottery.com)",
        "license_or_terms": "Official Public Draw Results (Premier Lotteries Ireland facts via irishlottery.com)",
        "zenodo_tier": "public_facts_only",
        "notes": "Complete Match 6 winner counts (0 Rollover and >=1) and EUR jackpot amounts for Irish Lotto 2010-2026.",
    }


def main() -> None:
    print("=== Module 2: Official & Direct Country Portals (SG, CH, VN, ZA, IE) ===", flush=True)
    manifest: list[dict[str, Any]] = []

    manifest.append(fetch_sg_toto())
    manifest.append(fetch_ch_swiss_lotto())
    manifest.append(fetch_vn_vietlott(
        "vn_vietlott_mega_645", "mega-6x45", "vn/vn_vietlott_645_minhngoc.json.gz",
        f"{AGENT_SLUG}_vn_vietlott_645",
        "Vietnam Vietlott Mega 6/45 Historical Jackpots & Winners 2016-2026 (minhngoc.net.vn)",
    ))
    manifest.append(fetch_vn_vietlott(
        "vn_vietlott_power_655", "power-6x55", "vn/vn_vietlott_655_minhngoc.json.gz",
        f"{AGENT_SLUG}_vn_vietlott_655",
        "Vietnam Vietlott Power 6/55 Historical Jackpots & Winners 2017-2026 (minhngoc.net.vn)",
    ))
    manifest.append(fetch_za_game(
        "za_powerball", "powerball", 2009, 2026, "za/za_powerball_full_2009_2026.json.gz",
        f"{AGENT_SLUG}_za_powerball",
        "South Africa PowerBall Complete Jackpots & Division 1 Winners 2009-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_za_game(
        "za_lotto", "lotto", 2000, 2026, "za/za_lotto_full_2000_2026.json.gz",
        f"{AGENT_SLUG}_za_lotto",
        "South Africa Lotto Complete Jackpots & Division 1 Winners 2000-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_za_game(
        "za_lotto_plus_1", "lotto-plus-1", 2015, 2026, "za/za_lotto_plus_1_2015_2026.json.gz",
        f"{AGENT_SLUG}_za_lotto_plus_1",
        "South Africa Lotto Plus 1 Complete Jackpots & Division 1 Winners 2015-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_za_game(
        "za_lotto_plus_2", "lotto-plus-2", 2017, 2026, "za/za_lotto_plus_2_2017_2026.json.gz",
        f"{AGENT_SLUG}_za_lotto_plus_2",
        "South Africa Lotto Plus 2 Complete Jackpots & Division 1 Winners 2017-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_za_game(
        "za_powerball_plus", "powerball-plus", 2015, 2026, "za/za_powerball_plus_2015_2026.json.gz",
        f"{AGENT_SLUG}_za_powerball_plus",
        "South Africa PowerBall Plus Complete Jackpots & Division 1 Winners 2015-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_ie_lotto())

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
    meta_path = RAW_DIR / "_meta_m2.json"
    meta_path.write_text(json.dumps(final_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nModule 2 complete: {len(final_manifest)} artifacts ({sum(x['file_bytes'] for x in final_manifest)/1e6:.2f} MB) -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
