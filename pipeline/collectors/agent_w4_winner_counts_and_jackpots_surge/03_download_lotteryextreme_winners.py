#!/usr/bin/env python3
"""Module 3: LotteryExtreme Multi-Country Per-Draw Prize Breakdowns (BE, GR, SK, PT, BG, HR, IS, NZ).

Downloads and caches strictly inside data/raw/agent_w4_winner_counts_and_jackpots_surge/le/:
  - Belgium: be_lotto (2000-2026)
  - Greece: gr_lotto (2000-2026), gr_tzoker (2003-2026)
  - Slovakia: sk_loto (2008-2026), sk_loto_5_35 (2012-2026), sk_euromiliony (2012-2026)
  - Portugal: pt_totoloto (2011-2026)
  - Bulgaria: bg_toto_all (bg_toto_6_49 + bg_toto_6_42 + bg_toto_5_35 — 2017-2026, 1 page per draw date!)
  - Croatia: hr_loto_7 (2024-2026), hr_loto_6 (2024-2026)
  - Iceland: is_lotto (2024-2026)
  - New Zealand: nz_lotto_powerball (2018-2026)

Every page extracts displayed date, displayed winning numbers (for 100% Ball+Date Lock!),
and ALL leaf prize-breakdown tables so Module 5 can verify zero fallbacks & zero blank tables!
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import re
import sys
import time
from pathlib import Path
from typing import Any, Callable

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


def load_db_dates(game_ids: list[str], min_year: int) -> list[str]:
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    ph = ",".join("?" for _ in game_ids)
    rows = con.execute(
        f"SELECT DISTINCT draw_date FROM draws WHERE game_id IN ({ph}) AND draw_year >= ? ORDER BY draw_date",
        [*game_ids, min_year],
    ).fetchall()
    con.close()
    return [r[0] for r in rows]


def extract_le_detail_payload(html: str, dt_iso: str) -> dict[str, Any]:
    soup = BeautifulSoup(html, "html.parser")
    # Remove dropdown selects so sidebar date menus never pollute body text!
    for sel in soup.find_all("select"):
        sel.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    # Extract displayed ball lists (displayball ul lists or ball spans/divs)
    ball_lists: list[list[str]] = []
    for ul in soup.select("ul.displayball, ul.balls, div.results"):
        items = [li.get_text(strip=True) for li in ul.find_all("li") if li.get_text(strip=True).isdigit()]
        if items:
            ball_lists.append(items)
    # Extract all non-navigation leaf tables
    tables: list[list[list[str]]] = []
    for t in soup.find_all("table"):
        if t.find("table"):
            continue
        txt = t.get_text(" ", strip=True)
        if any(skip in txt for skip in ["Home Page", "Quick Pick", "у дома", "Contact", "Write to us"]):
            continue
        rows = []
        for tr in t.find_all("tr"):
            cs = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
            if cs and any(cs):
                rows.append(cs)
        if rows:
            tables.append(rows)
    # Capture compact header text (for date verification!)
    h_texts = [el.get_text(" ", strip=True) for el in soup.select("h1, h2, h3, td.cx, tr.cy")][:6]
    # Also check exact date tokens anywhere in main text
    body_txt = soup.get_text(" ", strip=True)
    d_slash = f"{dt_iso[8:10]}/{dt_iso[5:7]}/{dt_iso[0:4]}"
    d_dot = f"{dt_iso[8:10]}.{dt_iso[5:7]}.{dt_iso[0:4]}"
    date_tokens = re.findall(r"\b(?:\d{4}-\d{2}-\d{2}|\d{2}[./]\d{2}[./]\d{4})\b", body_txt)[:8]
    return {
        "draw_date": dt_iso,
        "title": title,
        "headers": h_texts,
        "date_found": (dt_iso in body_txt) or (d_slash in body_txt) or (d_dot in body_txt),
        "date_tokens": date_tokens,
        "ball_lists": ball_lists,
        "tables": tables,
    }


def fetch_le_game(
    key: str,
    game_ids: list[str],
    min_year: int,
    url_fn: Callable[[str], str],
    rel: str,
    source_id: str,
    title: str,
    url_doc: str,
    workers: int = 12,
) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 5_000:
        print(f"  [cached] {key} -> {rel}", flush=True)
    else:
        dates = load_db_dates(game_ids, min_year)
        s = make_session(workers + 4)
        t0 = time.time()
        print(f"  [LE {key}] Fetching {len(dates):,} draw detail pages (min_year={min_year})...", flush=True)

        def fetch_one(dt_iso: str) -> dict[str, Any] | None:
            u = url_fn(dt_iso)
            for att in range(4):
                try:
                    r = s.get(u, timeout=14)
                    if r.status_code == 200 and len(r.content) > 1500:
                        return extract_le_detail_payload(r.text, dt_iso)
                    if r.status_code in {404, 410}:
                        return None
                    if r.status_code in {429, 503}:
                        time.sleep(1.2 * (att + 1))
                        continue
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return None

        records: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for item in ex.map(fetch_one, dates):
                if item:
                    records.append(item)

        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"key": key, "game_ids": game_ids, "min_year": min_year, "draws": records, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(
            f"  [OK] LE {key:18s}: {len(records):,}/{len(dates):,} pages in {time.time()-t0:.1f}s -> {rel} ({out.stat().st_size:,} B)",
            flush=True,
        )
    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": url_doc,
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via LotteryExtreme prize breakdown archive",
        "zenodo_tier": "public_facts_only",
        "notes": f"Per-draw prize breakdown HTML tables ({min_year}-2026) with exact top-tier winner counts (0 and >=1) and local currency payouts.",
    }


def main() -> None:
    print("=== Module 3: LotteryExtreme Multi-Country Per-Draw Prize Breakdowns ===", flush=True)
    jobs: list[tuple[str, list[str], int, Callable[[str], str], str, str, str, str]] = [
        # Start with fast/medium ones first, then the huge multi-decade ones!
        (
            "nz_lotto", ["nz_lotto_powerball"], 2018,
            lambda d: f"https://www.lotteryextreme.com/newzealand/lotto-winners({d})",
            "le/nz_lotto_winners_2018_2026.json.gz",
            f"{AGENT_SLUG}_nz_lotto_le",
            "New Zealand Lotto & Powerball Prize Breakdowns 2018-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/newzealand/lotto-winners",
        ),
        (
            "hr_loto_7", ["hr_loto_7"], 2024,
            lambda d: f"https://www.lotteryextreme.com/croatia/loto7-rezultati({d})",
            "le/hr_loto_7_winners_2024_2026.json.gz",
            f"{AGENT_SLUG}_hr_loto_7_le",
            "Croatia Loto 7 Prize Breakdowns 2024-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/croatia/loto7-results",
        ),
        (
            "hr_loto_6", ["hr_loto_6"], 2024,
            lambda d: f"https://www.lotteryextreme.com/croatia/loto6-rezultati({d})",
            "le/hr_loto_6_winners_2024_2026.json.gz",
            f"{AGENT_SLUG}_hr_loto_6_le",
            "Croatia Loto 6 Prize Breakdowns 2024-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/croatia/loto6-results",
        ),
        (
            "is_lotto", ["is_lotto"], 2024,
            lambda d: f"https://www.lotteryextreme.com/iceland/lotto-urslit/{d}",
            "le/is_lotto_winners_2024_2026.json.gz",
            f"{AGENT_SLUG}_is_lotto_le",
            "Iceland Lotto Prize Breakdowns 2024-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/iceland/lotto-results",
        ),
        (
            "bg_toto_all", ["bg_toto_6_49", "bg_toto_6_42", "bg_toto_5_35"], 2017,
            lambda d: f"https://www.lotteryextreme.com/toto2/results({d[8:10]}.{d[5:7]}.{d[0:4]})",
            "le/bg_toto_all_winners_2017_2026.json.gz",
            f"{AGENT_SLUG}_bg_toto_le",
            "Bulgaria Toto 2 (6/49, 6/42, 5/35) Prize Breakdowns 2017-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/toto2/649-results",
        ),
        (
            "pt_totoloto", ["pt_totoloto"], 2011,
            lambda d: f"https://www.lotteryextreme.com/portugal/totoloto-winners({d})",
            "le/pt_totoloto_winners_2011_2026.json.gz",
            f"{AGENT_SLUG}_pt_totoloto_le",
            "Portugal Totoloto Prize Breakdowns 2011-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/portugal/totoloto-results",
        ),
        (
            "be_lotto", ["be_lotto"], 2000,
            lambda d: f"https://www.lotteryextreme.com/belgium/lotto-results_details({d})",
            "le/be_lotto_winners_2000_2026.json.gz",
            f"{AGENT_SLUG}_be_lotto_le",
            "Belgium Lotto 6/45 Prize Breakdowns 2000-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/belgium/lotto-results",
        ),
        (
            "gr_lotto", ["gr_lotto"], 2000,
            lambda d: f"https://www.lotteryextreme.com/greece/lotto-winners({d})",
            "le/gr_lotto_winners_2000_2026.json.gz",
            f"{AGENT_SLUG}_gr_lotto_le",
            "Greece OPAP Lotto 6/49 Prize Breakdowns 2000-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/greece/lotto-results",
        ),
        (
            "gr_tzoker", ["gr_tzoker"], 2003,
            lambda d: f"https://www.lotteryextreme.com/greece/joker-winners({d})",
            "le/gr_tzoker_winners_2003_2026.json.gz",
            f"{AGENT_SLUG}_gr_tzoker_le",
            "Greece OPAP Tzoker 5/45+1/20 Prize Breakdowns 2003-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/greece/joker-results",
        ),
        (
            "sk_loto", ["sk_loto"], 2008,
            lambda d: f"https://www.lotteryextreme.com/slovakia/loto-winners({d})",
            "le/sk_loto_winners_2008_2026.json.gz",
            f"{AGENT_SLUG}_sk_loto_le",
            "Slovakia TIPOS LOTO 6/49 Prize Breakdowns 2008-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/slovakia/loto-results",
        ),
        (
            "sk_loto_5_35", ["sk_loto_5_35"], 2012,
            lambda d: f"https://www.lotteryextreme.com/slovakia/loto535-numbers({d})",
            "le/sk_loto_5_35_winners_2012_2026.json.gz",
            f"{AGENT_SLUG}_sk_loto_5_35_le",
            "Slovakia TIPOS LOTO 5 z 35 Prize Breakdowns 2012-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/slovakia/loto535-results",
        ),
        (
            "sk_euromiliony", ["sk_euromiliony"], 2012,
            lambda d: f"https://www.lotteryextreme.com/slovakia/euromiliony-numbers({d})",
            "le/sk_euromiliony_winners_2012_2026.json.gz",
            f"{AGENT_SLUG}_sk_euromiliony_le",
            "Slovakia TIPOS Euromiliony Prize Breakdowns 2012-2026 (LotteryExtreme)",
            "https://www.lotteryextreme.com/slovakia/euromiliony-results",
        ),
    ]

    manifest: list[dict[str, Any]] = []
    for key, gids, min_y, ufn, rel, sid, title, udoc in jobs:
        entry = fetch_le_game(key, gids, min_y, ufn, rel, sid, title, udoc, workers=12)
        p = RAW_DIR / rel
        if p.exists():
            manifest.append({
                **entry,
                "local_path": str(p.relative_to(REPO_ROOT)),
                "file_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
                "accessed_at": utc_now_iso(),
            })

    meta_path = RAW_DIR / "_meta_m3.json"
    meta_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nModule 3 complete: {len(manifest)} artifacts ({sum(x['file_bytes'] for x in manifest)/1e6:.2f} MB) -> {meta_path}", flush=True)


if __name__ == "__main__":
    main()
