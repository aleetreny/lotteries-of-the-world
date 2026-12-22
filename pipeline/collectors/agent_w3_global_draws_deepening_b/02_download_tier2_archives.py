#!/usr/bin/env python3
"""Step 2: Download Tier-2 multi-year open archives (South Africa winner enrichment, Taiwan Pilio, LotteryExtreme).

Writes strictly inside data/raw/agent_w3_global_draws_deepening_b/ and logs exact
provenance metadata to _meta_tier2.json.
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

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w3_global_draws_deepening_b"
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


# ---------------------------------------------------------------------------
# 1. South Africa Winner-Count Enrichment (za.national-lottery.com)
# ---------------------------------------------------------------------------
def fetch_south_africa_winners(game_slug: str, start_yr: int, end_yr: int, rel: str, source_id: str, title: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {source_id} -> {rel}", flush=True)
    else:
        s = make_session(12)

        def fetch_year(yr: int) -> list[dict[str, Any]]:
            ss = make_session(4)
            url = f"https://za.national-lottery.com/{game_slug}/results/{yr}-archive"
            for att in range(3):
                try:
                    r = ss.get(url, timeout=18)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        rows = []
                        for tr in soup.select("table tbody tr"):
                            tds = tr.find_all("td")
                            if len(tds) < 4:
                                continue
                            dt_txt = tds[0].get_text(" ", strip=True)
                            nums_txt = tds[1].get_text(" ", strip=True)
                            jp_txt = tds[2].get_text(" ", strip=True)
                            status_txt = tds[3].get_text(" ", strip=True)
                            a = tds[0].find("a", href=True) or tr.find("a", href=True)
                            href = a["href"] if a else ""
                            rows.append({
                                "year": yr,
                                "date_text": dt_txt,
                                "nums_text": nums_txt,
                                "jackpot_text": jp_txt,
                                "status_text": status_txt,
                                "detail_href": href,
                            })
                        return rows
                except Exception:
                    pass
                time.sleep(0.7 * (att + 1))
            return []

        all_rows: list[dict[str, Any]] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for batch in ex.map(fetch_year, range(start_yr, end_yr + 1)):
                all_rows.extend(batch)

        # For every non-Roll ("Won") row with a detail link, fetch exact Division 1 Winners count!
        won_items = [r for r in all_rows if ("roll" not in r["status_text"].lower()) and r["detail_href"]]
        print(f"  [ZA {game_slug}] {len(all_rows)} archive rows ({len(won_items)} 'Won' detail pages to fetch)...", flush=True)

        def fetch_detail(href: str) -> tuple[str, dict[str, Any]]:
            ss = make_session(4)
            u = f"https://za.national-lottery.com{href}" if href.startswith("/") else href
            for att in range(3):
                try:
                    r = ss.get(u, timeout=15)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        for tr in soup.select("table tr"):
                            cells = [td.get_text(" ", strip=True) for td in tr.find_all(["th", "td"])]
                            if len(cells) >= 4 and cells[0].strip() in {"1", "Div 1", "Division 1"}:
                                return href, {"div1_cells": cells}
                        return href, {"div1_cells": []}
                except Exception:
                    pass
                time.sleep(0.5 * (att + 1))
            return href, {"div1_cells": []}

        detail_map: dict[str, dict[str, Any]] = {}
        unique_hrefs = sorted({r["detail_href"] for r in won_items})
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for href, info in ex.map(fetch_detail, unique_hrefs):
                detail_map[href] = info

        for r in all_rows:
            if r["detail_href"] in detail_map:
                r["div1_cells"] = detail_map[r["detail_href"]]["div1_cells"]

        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"game": game_slug, "rows": all_rows, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        n_div1 = sum(1 for r in all_rows if r.get("div1_cells"))
        print(f"  [OK] {source_id}: {len(all_rows)} draws, {n_div1}/{len(won_items)} Won detail pages -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": f"https://za.national-lottery.com/{game_slug}/results/{start_yr}-archive..{end_yr}-archive",
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via za.national-lottery.com",
        "zenodo_tier": "public_facts_only",
        "notes": f"Annual archive + Division 1 winner breakdowns ({start_yr}-{end_yr}) for exact jackpot_winners enrichment.",
    }


# ---------------------------------------------------------------------------
# 2. Taiwan Pilio Archives (3-Star, 4-Star, Win-Win 12/24)
# ---------------------------------------------------------------------------
def fetch_pilio_game(slug: str, base_url: str, rel: str, source_id: str, title: str, notes: str) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] {source_id} -> {rel}", flush=True)
    else:
        s = make_session(10)
        r0 = s.get(base_url, timeout=20)
        r0.encoding = "utf-8"
        pages = [int(p) for p in re.findall(r"indexpage=(\d+)", r0.text)]
        max_page = max(pages) if pages else 1
        print(f"  [TW {slug}] discovered {max_page} pages at {base_url}", flush=True)

        def get_page(p: int) -> tuple[int, list[list[str]]]:
            ss = make_session(4)
            u = f"{base_url}?indexpage={p}&orderby=new"
            for att in range(3):
                try:
                    r = ss.get(u, timeout=20)
                    if r.status_code == 200 and len(r.content) > 800:
                        r.encoding = "utf-8"
                        soup = BeautifulSoup(r.text, "html.parser")
                        rows = []
                        for tr in soup.find_all("tr"):
                            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
                            if len(tds) >= 2 and re.search(r"\d{2}/\d{2}", tds[0]):
                                rows.append(tds[:4])
                        return p, rows
                except Exception:
                    pass
                time.sleep(0.6 * (att + 1))
            return p, []

        all_rows: list[dict[str, Any]] = []
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
            for p, rows in ex.map(get_page, range(1, max_page + 1)):
                for r in rows:
                    all_rows.append({"page": p, "cells": r})

        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump({"base_url": base_url, "max_page": max_page, "rows": all_rows, "accessed_at": utc_now_iso()}, f, ensure_ascii=False)
        print(f"  [OK] {source_id}: {len(all_rows):,} raw rows ({max_page} pages in {time.time()-t0:.1f}s) -> {rel} ({out.stat().st_size:,} B)", flush=True)

    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": base_url,
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via pilio.idv.tw mirror",
        "zenodo_tier": "public_facts_only",
        "notes": notes,
    }


# ---------------------------------------------------------------------------
# 3. LotteryExtreme Monthly Archives (non-CAPTCHA POST)
# ---------------------------------------------------------------------------
def iter_ym(start_ym: tuple[int, int], end_ym: tuple[int, int]) -> list[tuple[int, int]]:
    out = []
    y, m = start_ym
    ey, em = end_ym
    while (y, m) <= (ey, em):
        out.append((y, m))
        m += 1
        if m > 12:
            m = 1
            y += 1
    return out


def fetch_lotteryextreme(
    path: str,
    ym_list: list[tuple[int, int]],
    form_kind: str,
    rel: str,
    source_id: str,
    title: str,
    notes: str,
    workers: int = 8,
) -> dict[str, Any]:
    out = RAW_DIR / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://www.lotteryextreme.com/{path}"
    if out.exists() and out.stat().st_size > 1000:
        print(f"  [cached] LE {path} -> {rel}", flush=True)
    else:
        def fetch_one(ym: tuple[int, int]) -> tuple[str, str]:
            s = make_session(4)
            y, m = ym
            ym_str = f"{y:04d}-{m:02d}"
            if form_kind == "mode_month":
                data = {"mode": "month", "year_month": ym_str}
            elif form_kind == "rok_msc":
                data = {"data_rok": str(y), "data_msc": str(m)}
            elif form_kind == "rokmsc":
                data = {"tryb": "rokmsc", "_month": str(m), "_year": str(y)}
            elif form_kind == "xmiesiac":
                data = {"tryb": "xmiesiac", "data_m": str(m), "data_r": str(y)}
            else:
                raise ValueError(form_kind)

            for att in range(3):
                try:
                    r = s.post(url, data=data, timeout=20)
                    if r.status_code == 200:
                        soup = BeautifulSoup(r.text, "html.parser")
                        tbls = soup.select("table.results2, table.results3, table.results, table.lotterygame2")
                        if not tbls:
                            cand = []
                            for t in soup.find_all("table"):
                                if t.get("class"):
                                    continue
                                txt = t.get_text(" ", strip=True)
                                if str(y) in txt and "LotteryExtreme.com" not in txt[:80] and len(txt) > 30:
                                    cand.append(t)
                            tbls = [t for t in cand if not any(o in t.descendants for o in cand if o is not t)]
                        chunk = "\n".join(str(t) for t in tbls)
                        return ym_str, chunk
                except Exception:
                    pass
                time.sleep(0.7 * (att + 1))
            return ym_str, ""

        months_map: dict[str, str] = {}
        t0 = time.time()
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for ym_str, chunk in ex.map(fetch_one, ym_list):
                if chunk:
                    months_map[ym_str] = chunk
        payload = {
            "path": path,
            "url": url,
            "form_kind": form_kind,
            "requested_months": len(ym_list),
            "months_collected": len(months_map),
            "accessed_at": utc_now_iso(),
            "months": {k: months_map[k] for k in sorted(months_map)},
        }
        with gzip.open(out, "wt", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        print(
            f"  [OK] LE {path:34s}: {len(months_map):3d}/{len(ym_list):3d} mos ({time.time()-t0:5.1f}s) -> {rel} ({out.stat().st_size:,} B)",
            flush=True,
        )

    return {
        "source_id": source_id,
        "rel_path": rel,
        "url": url,
        "title": title,
        "license_or_terms": "Official Public Draw Results (Facts) via LotteryExtreme",
        "zenodo_tier": "public_facts_only",
        "notes": notes,
    }


def main() -> None:
    manifest: list[dict[str, Any]] = []

    print("=== 1. South Africa Winner-Count Enrichment (PowerBall 2009-2026 & Lotto 2000-2026) ===", flush=True)
    manifest.append(fetch_south_africa_winners(
        "powerball", 2009, 2026, "za/za_powerball_winners_2009_2026.json.gz",
        f"{AGENT_SLUG}_za_powerball_winners",
        "South Africa PowerBall Historical Jackpots & Division 1 Winners 2009-2026 (za.national-lottery.com)",
    ))
    manifest.append(fetch_south_africa_winners(
        "lotto", 2000, 2026, "za/za_lotto_winners_2000_2026.json.gz",
        f"{AGENT_SLUG}_za_lotto_winners",
        "South Africa Lotto Historical Jackpots & Division 1 Winners 2000-2026 (za.national-lottery.com)",
    ))

    print("\n=== 2. Taiwan Pilio Archives (3-Star, 4-Star, Win-Win 12/24) ===", flush=True)
    manifest.append(fetch_pilio_game(
        "tw_3_star", "https://www.pilio.idv.tw/lto/list3.asp", "tw/pilio_tw_3star.json.gz",
        f"{AGENT_SLUG}_tw_3star_pilio",
        "Taiwan Lottery 3-Star (3-Digit) Historical Draws (pilio.idv.tw)",
        "Complete paginated archive of Taiwan Lottery 3-Star daily draws.",
    ))
    manifest.append(fetch_pilio_game(
        "tw_4_star", "https://www.pilio.idv.tw/lto/list4.asp", "tw/pilio_tw_4star.json.gz",
        f"{AGENT_SLUG}_tw_4star_pilio",
        "Taiwan Lottery 4-Star (4-Digit) Historical Draws (pilio.idv.tw)",
        "Complete paginated archive of Taiwan Lottery 4-Star daily draws.",
    ))
    manifest.append(fetch_pilio_game(
        "tw_win_win", "https://www.pilio.idv.tw/lto12/list.asp", "tw/pilio_tw_winwin.json.gz",
        f"{AGENT_SLUG}_tw_winwin_pilio",
        "Taiwan Lottery Win-Win 12/24 Historical Draws 2018-2026 (pilio.idv.tw)",
        "Complete paginated archive of Taiwan Lottery Win-Win 12/24 draws.",
    ))

    print("\n=== 3. LotteryExtreme Multi-Country Europe, APAC & Africa Archives ===", flush=True)
    le_jobs = [
        # NEW COUNTRIES: Luxembourg (with winners!) & Mozambique!
        ("luxembourg/high5/results", iter_ym((2018, 1), (2026, 12)), "mode_month", "lu/lu_high5_le.json.gz",
         f"{AGENT_SLUG}_lu_high5_le", "Luxembourg Loterie Nationale High 5 (5/32) Archive with Winners (LotteryExtreme)",
         "Includes 5/32 winning numbers and exact Match 5/5 winner counts & EUR payouts."),
        ("mozambique/mega-jackpot/results", iter_ym((2018, 1), (2026, 12)), "mode_month", "mz/mz_mega_jackpot_le.json.gz",
         f"{AGENT_SLUG}_mz_mega_jackpot_le", "Mozambique SOJOGO Mega Jackpot (5/36) Archive (LotteryExtreme)",
         "Weekly Mozambique national lottery 5/36 archive."),
        # Slovakia: Loto 5/35, Keno 10 (20/80), Euromiliony (7/33+1/6)
        ("slovakia/loto535-results", iter_ym((1995, 1), (2026, 12)), "mode_month", "sk/sk_loto535_le.json.gz",
         f"{AGENT_SLUG}_sk_loto535_le", "Slovakia TIPOS LOTO 5 z 35 Archive 1995-2026 (LotteryExtreme)",
         "Multi-decade Slovakia LOTO 5/35 archive."),
        ("slovakia/keno10-results", iter_ym((2000, 1), (2026, 12)), "mode_month", "sk/sk_keno10_le.json.gz",
         f"{AGENT_SLUG}_sk_keno10_le", "Slovakia TIPOS KENO 10 (20/80) Archive 2000-2026 (LotteryExtreme)",
         "Daily Slovakia KENO 10 (20/80) draws since 2000."),
        ("slovakia/euromiliony-results", iter_ym((2004, 1), (2026, 12)), "mode_month", "sk/sk_euromiliony_le.json.gz",
         f"{AGENT_SLUG}_sk_euromiliony_le", "Slovakia TIPOS Euromiliony (7/33+1/6) Archive 2004-2026 (LotteryExtreme)",
         "Slovakia TIPOS Euromiliony draws since 2004."),
        # Croatia: Sve ili Nista (11/22)
        ("croatia/sve-ili-nista/results", iter_ym((2023, 1), (2026, 12)), "mode_month", "hr/hr_sve_ili_nista_le.json.gz",
         f"{AGENT_SLUG}_hr_sve_ili_nista_le", "Croatia Hrvatska Lutrija Sve ili Nista (11/22) Archive (LotteryExtreme)",
         "Daily Croatia 11/22 All-or-Nothing draws."),
        # Greece: Proto (7-digit) & Extra 5 (5/35)
        ("greece/proto-results", iter_ym((2000, 1), (2026, 12)), "mode_month", "gr/gr_proto_le.json.gz",
         f"{AGENT_SLUG}_gr_proto_le", "Greece OPAP Proto (7-Digit) Archive 2000-2026 (LotteryExtreme)",
         "Multi-decade Greece OPAP Proto 7-digit draws."),
        ("greece/extra5-results", iter_ym((2002, 1), (2026, 12)), "mode_month", "gr/gr_extra5_le.json.gz",
         f"{AGENT_SLUG}_gr_extra5_le", "Greece OPAP Extra 5 (5/35) Archive 2002-2026 (LotteryExtreme)",
         "Daily/twice-daily Greece OPAP Extra 5 (5/35) draws."),
        # New Zealand: Keno (20/80) & Bullseye (6-digit)
        ("newzealand/keno-results", iter_ym((2013, 1), (2026, 12)), "mode_month", "nz/nz_keno_le.json.gz",
         f"{AGENT_SLUG}_nz_keno_le", "New Zealand Lotto NZ Keno (20/80) Archive 2013-2026 (LotteryExtreme)",
         "4x-daily New Zealand Keno 20/80 draws."),
        ("newzealand/bullseye-results", iter_ym((2009, 10), (2026, 12)), "mode_month", "nz/nz_bullseye_le.json.gz",
         f"{AGENT_SLUG}_nz_bullseye_le", "New Zealand Lotto NZ Bullseye (6-Digit) Archive 2009-2026 (LotteryExtreme)",
         "Daily New Zealand Bullseye 6-digit (000000-999999) draws."),
        # Ireland: Daily Million (6/39+1)
        ("ireland/dailymillion-results", iter_ym((2014, 1), (2026, 12)), "rok_msc", "ie/ie_daily_million_le.json.gz",
         f"{AGENT_SLUG}_ie_daily_million_le", "Ireland National Lottery Daily Million (6/39+1) Archive 2014-2026 (LotteryExtreme)",
         "Twice-daily Ireland Daily Million 6/39 + 1 bonus draws."),
        # Belgium: Keno (20/70), Pick 3 (3-digit), Joker+ (6-digit)
        ("belgium/keno-results", iter_ym((1995, 1), (2026, 12)), "mode_month", "be/be_keno_le.json.gz",
         f"{AGENT_SLUG}_be_keno_le", "Belgium Nationale Loterij Keno (20/70) Archive 1995-2026 (LotteryExtreme)",
         "Daily Belgium Keno 20/70 draws since 1995."),
        ("belgium/pick3-results", iter_ym((2002, 1), (2026, 12)), "mode_month", "be/be_pick3_le.json.gz",
         f"{AGENT_SLUG}_be_pick3_le", "Belgium Nationale Loterij Pick 3 (3-Digit) Archive 2002-2026 (LotteryExtreme)",
         "Daily Belgium Pick 3 (000-999) draws."),
        ("belgium/jokerplus-results", iter_ym((2011, 1), (2026, 12)), "rokmsc", "be/be_joker_plus_le.json.gz",
         f"{AGENT_SLUG}_be_joker_plus_le", "Belgium Nationale Loterij Joker+ (6-Digit + Zodiac) Archive 2011-2026 (LotteryExtreme)",
         "Daily Belgium Joker+ 6-digit + zodiac sign draws."),
        # Ukraine: Keno (20/80) & Loto Triyka (3-digit)
        ("ukraine/keno-results", iter_ym((2001, 1), (2026, 12)), "mode_month", "ua/ua_keno_le.json.gz",
         f"{AGENT_SLUG}_ua_keno_le", "Ukraine UNL Keno (20/80) Archive 2001-2026 (LotteryExtreme)",
         "Daily Ukraine Keno 20/80 draws."),
        ("ukraine/lottotriyka-results", iter_ym((2004, 1), (2026, 12)), "mode_month", "ua/ua_loto_triyka_le.json.gz",
         f"{AGENT_SLUG}_ua_loto_triyka_le", "Ukraine UNL Loto Triyka (3-Digit) Archive 2004-2026 (LotteryExtreme)",
         "Daily Ukraine Loto Triyka 3-digit draws."),
        # Lithuania: Keno (20/60)
        ("lithuania/keno-results", iter_ym((2000, 1), (2026, 12)), "mode_month", "lt/lt_keno_le.json.gz",
         f"{AGENT_SLUG}_lt_keno_le", "Lithuania Olifeja Keno Loto (20/60) Archive 2000-2026 (LotteryExtreme)",
         "Multi-daily Lithuania Keno 20/60 draws."),
        # Latvia: Latloto 5/35 & Dzokers (6-digit)
        ("Latvia/latloto/results", iter_ym((2024, 1), (2026, 12)), "mode_month", "lv/lv_latloto_le.json.gz",
         f"{AGENT_SLUG}_lv_latloto_le", "Latvia Latvijas Loto Latloto 5/35 Archive 2024-2026 (LotteryExtreme)",
         "Latvia Latloto 5/35 + 1 bonus draws."),
        ("Latvia/dzokers-results", iter_ym((2000, 1), (2026, 12)), "mode_month", "lv/lv_dzokers_le.json.gz",
         f"{AGENT_SLUG}_lv_dzokers_le", "Latvia Latvijas Loto Dzokers (6-Digit) Archive 2000-2026 (LotteryExtreme)",
         "Latvia Dzokers 6-digit draws since 2000."),
        # Bulgaria: Toto 2 5/35
        ("toto2/535-results", iter_ym((2016, 1), (2026, 12)), "xmiesiac", "bg/bg_toto_535_le.json.gz",
         f"{AGENT_SLUG}_bg_toto_535_le", "Bulgaria Sports Totalizator Toto 2 5/35 Archive 2016-2026 (LotteryExtreme)",
         "Dual-draw Bulgaria Toto 2 5/35 draws."),
        # Romania: Noroc (7-digit)
        ("Romania/noroc-results", iter_ym((2000, 1), (2026, 12)), "mode_month", "ro/ro_noroc_le.json.gz",
         f"{AGENT_SLUG}_ro_noroc_le", "Romania Loteria Romana Noroc (7-Digit) Archive 2000-2026 (LotteryExtreme)",
         "Romania Noroc 7-digit draws since 2000."),
    ]
    for path, ym_list, fkind, rel, sid, title, notes in le_jobs:
        e = fetch_lotteryextreme(path, ym_list, fkind, rel, sid, title, notes, workers=8)
        manifest.append(e)

    # Stamp SHA-256 & sizes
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
    out_meta = RAW_DIR / "_meta_tier2.json"
    out_meta.write_text(json.dumps(final_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in final_manifest) / 1e6
    print(f"\nTier-2 complete: {len(final_manifest)} raw artifacts ({tot_mb:.2f} MB) -> {out_meta}", flush=True)


if __name__ == "__main__":
    main()
