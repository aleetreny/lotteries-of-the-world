#!/usr/bin/env python3
"""Step 1: Fetch 24 brand-new countries + 4 thin-country deepening games from LotteryGuru.

Writes strictly inside data/raw/agent_w4_world_new_countries_draws/lotteryguru/
and records full SHA-256 provenance metadata in _meta_lotteryguru.json.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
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

AGENT_SLUG = "agent_w4_world_new_countries_draws"
RAW_DIR = DATA_RAW / AGENT_SLUG / "lotteryguru"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

# 24 brand-new ISO2 countries (all verified present in data/curated/countries.csv)
# + 7 new games deepening thin existing countries (AZ, CY, MT, RS).
GAMES: list[dict[str, Any]] = [
    # --- EUROPE (NEW: BY) ---
    {"iso2": "BY", "key": "by_sportloto_6_49", "path": "belarus-lottery-results/by-sportloto-6-49/by-sportloto-6-49-results-history", "title": "Belarus Sport-Pari Sportloto 6/49 Results (LotteryGuru)"},
    {"iso2": "BY", "key": "by_sportloto_5_36", "path": "belarus-lottery-results/by-sportloto-5-36/by-sportloto-5-36-results-history", "title": "Belarus Sport-Pari Sportloto 5/36 Results (LotteryGuru)"},
    {"iso2": "BY", "key": "by_keno", "path": "belarus-lottery-results/by-keno/by-keno-results-history", "title": "Belarus Sport-Pari Keno Results (LotteryGuru)"},

    # --- EUROPE / CAUCASUS THIN-COUNTRY DEEPENING (AZ, CY, MT, RS) ---
    {"iso2": "AZ", "key": "az_4_4", "path": "azerbaijan-lottery-results/az-4-4/az-4-4-results-history", "title": "Azerbaijan Azerlotereya 4+4 Results (LotteryGuru)"},
    {"iso2": "AZ", "key": "az_super_keno", "path": "azerbaijan-lottery-results/az-super-keno/az-super-keno-results-history", "title": "Azerbaijan Azerlotereya Super Keno Results (LotteryGuru)"},
    {"iso2": "CY", "key": "cy_extra_5", "path": "cyprus-lottery-results/cy-extra-5/cy-extra-5-results-history", "title": "Cyprus OPAP Extra 5 Results (LotteryGuru)"},
    {"iso2": "CY", "key": "cy_joker", "path": "cyprus-lottery-results/cy-joker/cy-joker-results-history", "title": "Cyprus OPAP Joker Results (LotteryGuru)"},
    {"iso2": "MT", "key": "mt_super_5_plus", "path": "malta-lottery-results/mt-super-5-plus/mt-super-5-plus-results-history", "title": "Malta National Lottery Super 5 Plus Results (LotteryGuru)"},
    {"iso2": "RS", "key": "rs_loto_plus", "path": "serbia-lottery-results/rs-loto-plus/rs-loto-plus-results-history", "title": "Serbia Loto Plus 7/39 Results (LotteryGuru)"},
    {"iso2": "RS", "key": "rs_loto_5", "path": "serbia-lottery-results/rs-loto-5/rs-loto-5-results-history", "title": "Serbia Loto 5 Results (LotteryGuru)"},

    # --- AFRICA (5 NEW: BJ, MW, UG, ZM, ZW) ---
    {"iso2": "BJ", "key": "bj_loto_5_90", "path": "benin-lottery-results/bj-loto-5-90/bj-loto-5-90-results-history", "title": "Benin LNB Loto 5/90 Results (LotteryGuru)"},
    {"iso2": "MW", "key": "mw_mega_jackpot", "path": "malawi-lottery-results/mw-mega-jackpot/mw-mega-jackpot-results-history", "title": "Malawi National Lottery Mega Jackpot Results (LotteryGuru)"},
    {"iso2": "UG", "key": "ug_lotto", "path": "uganda-lottery-results/ug-lotto/ug-lotto-results-history", "title": "Uganda National Lottery Lotto Results (LotteryGuru)"},
    {"iso2": "UG", "key": "ug_powerball", "path": "uganda-lottery-results/ug-powerball/ug-powerball-results-history", "title": "Uganda National Lottery PowerBall Results (LotteryGuru)"},
    {"iso2": "ZM", "key": "zm_jackpot_6_38", "path": "zambia-lottery-results/zm-jackpot-6-38/zm-jackpot-6-38-results-history", "title": "Zambia Lotto Jackpot 6/38 Results (LotteryGuru)"},
    {"iso2": "ZM", "key": "zm_mega_jackpot", "path": "zambia-lottery-results/zm-mega-jackpot/zm-mega-jackpot-results-history", "title": "Zambia Lotto Mega Jackpot Results (LotteryGuru)"},
    {"iso2": "ZM", "key": "zm_6_of_90_daily", "path": "zambia-lottery-results/zm-6-of-90-daily/zm-6-of-90-daily-results-history", "title": "Zambia Lotto 6/90 Daily Results (LotteryGuru)"},
    {"iso2": "ZM", "key": "zm_africa_millions", "path": "zambia-lottery-results/zm-africa-millions/zm-africa-millions-results-history", "title": "Zambia Africa Millions Results (LotteryGuru)"},
    {"iso2": "ZM", "key": "zm_zambia_millions", "path": "zambia-lottery-results/zm-zambia-millions/zm-zambia-millions-results-history", "title": "Zambia Millions Results (LotteryGuru)"},
    {"iso2": "ZW", "key": "zw_bonus_lotto", "path": "zimbabwe-lottery-results/zw-bonus-lotto/zw-bonus-lotto-results-history", "title": "Zimbabwe Bonus Lotto Results (LotteryGuru)"},
    {"iso2": "ZW", "key": "zw_pink_lotto", "path": "zimbabwe-lottery-results/zw-pink-lotto/zw-pink-lotto-results-history", "title": "Zimbabwe Pink Lotto Results (LotteryGuru)"},

    # --- ASIA-PACIFIC (3 NEW: KH, LK, UZ) ---
    {"iso2": "LK", "key": "lk_ada_kotipathi", "path": "sri-lanka-lottery-results/lk-ada-kotipathi/lk-ada-kotipathi-results-history", "title": "Sri Lanka DLB Ada Kotipathi Results (LotteryGuru)"},
    {"iso2": "LK", "key": "lk_development_fortune", "path": "sri-lanka-lottery-results/lk-development-fortune/lk-development-fortune-results-history", "title": "Sri Lanka DLB Development Fortune Results (LotteryGuru)"},
    {"iso2": "LK", "key": "lk_jayoda", "path": "sri-lanka-lottery-results/lk-jayoda/lk-jayoda-results-history", "title": "Sri Lanka DLB Jayoda Results (LotteryGuru)"},
    {"iso2": "LK", "key": "lk_super_ball", "path": "sri-lanka-lottery-results/lk-super-ball/lk-super-ball-results-history", "title": "Sri Lanka DLB Super Ball Results (LotteryGuru)"},
    {"iso2": "KH", "key": "kh_grand_dragon_4d", "path": "cambodia-lottery-results/kh-grand-dragon-lotto-4d/kh-grand-dragon-lotto-4d-results-history", "title": "Cambodia Grand Dragon Lotto 4D Results (LotteryGuru)"},
    {"iso2": "KH", "key": "kh_good_4d", "path": "cambodia-lottery-results/kh-good-4d/kh-good-4d-results-history", "title": "Cambodia Good 4D Results (LotteryGuru)"},
    {"iso2": "KH", "key": "kh_perdana_4d", "path": "cambodia-lottery-results/kh-perdana-4d/kh-perdana-4d-results-history", "title": "Cambodia Perdana 4D Results (LotteryGuru)"},
    {"iso2": "UZ", "key": "uz_omad_lotto", "path": "uzbekistan-lottery-results/uz-omad-lotto/uz-omad-lotto-results-history", "title": "Uzbekistan Omad Lotto 5/36 Results (LotteryGuru)"},
    {"iso2": "UZ", "key": "uz_sharqona_lotto", "path": "uzbekistan-lottery-results/uz-sharqona-lotto/uz-sharqona-lotto-results-history", "title": "Uzbekistan Sharqona Lotto 6/36 Results (LotteryGuru)"},
    {"iso2": "UZ", "key": "uz_super_lotto", "path": "uzbekistan-lottery-results/uz-super-lotto/uz-super-lotto-results-history", "title": "Uzbekistan Super Lotto Results (LotteryGuru)"},

    # --- CARIBBEAN & CENTRAL/SOUTH AMERICA (15 NEW: AG, AW, BB, BM, BZ, CW, DM, GD, GY, HN, KN, LC, SX, VC, VI) ---
    {"iso2": "AG", "key": "ag_super_lotto", "path": "antigua-and-barbuda-lottery-results/ag-super-lotto/ag-super-lotto-results-history", "title": "Antigua & Barbuda Super Lotto Results (LotteryGuru)"},
    {"iso2": "AG", "key": "ag_lucky_pick", "path": "antigua-and-barbuda-lottery-results/ag-lucky-pick/ag-lucky-pick-results-history", "title": "Antigua & Barbuda Lucky Pick Results (LotteryGuru)"},
    {"iso2": "AG", "key": "ag_pick_3", "path": "antigua-and-barbuda-lottery-results/ag-pick-3/ag-pick-3-results-history", "title": "Antigua & Barbuda Pick 3 Results (LotteryGuru)"},
    {"iso2": "AG", "key": "ag_pick_4", "path": "antigua-and-barbuda-lottery-results/ag-pick-4/ag-pick-4-results-history", "title": "Antigua & Barbuda Pick 4 Results (LotteryGuru)"},

    {"iso2": "AW", "key": "aw_lotto_5", "path": "aruba-lottery-results/aw-lotto-5/aw-lotto-5-results-history", "title": "Aruba Lotto 5 Results (LotteryGuru)"},
    {"iso2": "AW", "key": "aw_mini_mega", "path": "aruba-lottery-results/aw-mini-mega/aw-mini-mega-results-history", "title": "Aruba Mini Mega Results (LotteryGuru)"},
    {"iso2": "AW", "key": "aw_lotto_di_dia", "path": "aruba-lottery-results/aw-lotto-di-dia/aw-lotto-di-dia-results-history", "title": "Aruba Lotto di Dia Results (LotteryGuru)"},
    {"iso2": "AW", "key": "aw_big_4", "path": "aruba-lottery-results/aw-big-4/aw-big-4-results-history", "title": "Aruba Big 4 Results (LotteryGuru)"},
    {"iso2": "AW", "key": "aw_lucky_3", "path": "aruba-lottery-results/aw-lucky-3/aw-lucky-3-results-history", "title": "Aruba Lucky 3 Results (LotteryGuru)"},

    {"iso2": "BB", "key": "bb_super_lotto", "path": "barbados-lottery-results/bb-super-lotto/bb-super-lotto-results-history", "title": "Barbados Super Lotto Results (LotteryGuru)"},
    {"iso2": "BB", "key": "bb_mega_6", "path": "barbados-lottery-results/bb-mega-6/bb-mega-6-results-history", "title": "Barbados Mega 6 Results (LotteryGuru)"},
    {"iso2": "BB", "key": "bb_pick_3", "path": "barbados-lottery-results/bb-pick-3/bb-pick-3-results-history", "title": "Barbados Pick 3 Results (LotteryGuru)"},
    {"iso2": "BB", "key": "bb_pick_4", "path": "barbados-lottery-results/bb-pick-4/bb-pick-4-results-history", "title": "Barbados Pick 4 Results (LotteryGuru)"},

    {"iso2": "BM", "key": "bm_lucky_pick", "path": "bermuda-lottery-results/bm-lucky-pick/bm-lucky-pick-results-history", "title": "Bermuda Caribbean Lottery Lucky Pick Results (LotteryGuru)"},
    {"iso2": "BM", "key": "bm_pick_3", "path": "bermuda-lottery-results/bm-pick-3/bm-pick-3-results-history", "title": "Bermuda Caribbean Lottery Pick 3 Results (LotteryGuru)"},
    {"iso2": "BM", "key": "bm_pick_4", "path": "bermuda-lottery-results/bm-pick-4/bm-pick-4-results-history", "title": "Bermuda Caribbean Lottery Pick 4 Results (LotteryGuru)"},

    {"iso2": "BZ", "key": "bz_fantasy_5", "path": "belize-lottery-results/bz-fantasy-5/bz-fantasy-5-results-history", "title": "Belize Fantasy 5 Results (LotteryGuru)"},
    {"iso2": "BZ", "key": "bz_pick_3", "path": "belize-lottery-results/bz-pick-3/bz-pick-3-results-history", "title": "Belize Pick 3 Results (LotteryGuru)"},

    {"iso2": "CW", "key": "cw_korsou", "path": "curacao-lottery-results/cw-korsou/cw-korsou-results-history", "title": "Curacao Wega di Number Korsou Results (LotteryGuru)"},

    {"iso2": "DM", "key": "dm_super_6", "path": "dominica-lottery-results/dm-super-6/dm-super-6-results-history", "title": "Dominica National Lottery Super 6 Results (LotteryGuru)"},
    {"iso2": "DM", "key": "dm_powerball", "path": "dominica-lottery-results/dm-powerball/dm-powerball-results-history", "title": "Dominica National Lottery Powerball Results (LotteryGuru)"},
    {"iso2": "DM", "key": "dm_daily_3", "path": "dominica-lottery-results/dm-daily-3/dm-daily-3-results-history", "title": "Dominica National Lottery Daily 3 Results (LotteryGuru)"},
    {"iso2": "DM", "key": "dm_play_4", "path": "dominica-lottery-results/dm-play-4/dm-play-4-results-history", "title": "Dominica National Lottery Play 4 Results (LotteryGuru)"},

    {"iso2": "GD", "key": "gd_lotto", "path": "grenada-lottery-results/gd-lotto/gd-lotto-results-history", "title": "Grenada NLA Lotto Results (LotteryGuru)"},
    {"iso2": "GD", "key": "gd_super_6", "path": "grenada-lottery-results/gd-super-6/gd-super-6-results-history", "title": "Grenada NLA Super 6 Results (LotteryGuru)"},
    {"iso2": "GD", "key": "gd_daily_pick_3", "path": "grenada-lottery-results/gd-daily-pick-3/gd-daily-pick-3-results-history", "title": "Grenada NLA Daily Pick 3 Results (LotteryGuru)"},
    {"iso2": "GD", "key": "gd_daily_cash_4", "path": "grenada-lottery-results/gd-daily-cash-4/gd-daily-cash-4-results-history", "title": "Grenada NLA Daily Cash 4 Results (LotteryGuru)"},

    {"iso2": "GY", "key": "gy_lotto_supa_6", "path": "guyana-lottery-results/gy-lotto-supa-6/gy-lotto-supa-6-results-history", "title": "Guyana Lottery Lotto Supa 6 Results (LotteryGuru)"},
    {"iso2": "GY", "key": "gy_daily_millions", "path": "guyana-lottery-results/gy-daily-millions/gy-daily-millions-results-history", "title": "Guyana Lottery Daily Millions Results (LotteryGuru)"},
    {"iso2": "GY", "key": "gy_lucky_3", "path": "guyana-lottery-results/gy-lucky-3/gy-lucky-3-results-history", "title": "Guyana Lottery Lucky 3 Results (LotteryGuru)"},

    {"iso2": "HN", "key": "hn_loto_super_premio", "path": "honduras-lottery-results/hn-loto-super-premio/hn-loto-super-premio-results-history", "title": "Honduras LOTO Super Premio 6/33 Results (LotteryGuru)"},
    {"iso2": "HN", "key": "hn_pega_3", "path": "honduras-lottery-results/hn-pega-3/hn-pega-3-results-history", "title": "Honduras LOTO Pega 3 Results (LotteryGuru)"},

    {"iso2": "KN", "key": "kn_super_lotto", "path": "saint-kitts-and-nevis-lottery-results/kn-super-lotto/kn-super-lotto-results-history", "title": "Saint Kitts & Nevis Super Lotto Results (LotteryGuru)"},
    {"iso2": "KN", "key": "kn_lucky_pick", "path": "saint-kitts-and-nevis-lottery-results/kn-lucky-pick/kn-lucky-pick-results-history", "title": "Saint Kitts & Nevis Lucky Pick Results (LotteryGuru)"},
    {"iso2": "KN", "key": "kn_pick_3", "path": "saint-kitts-and-nevis-lottery-results/kn-pick-3/kn-pick-3-results-history", "title": "Saint Kitts & Nevis Pick 3 Results (LotteryGuru)"},
    {"iso2": "KN", "key": "kn_pick_4", "path": "saint-kitts-and-nevis-lottery-results/kn-pick-4/kn-pick-4-results-history", "title": "Saint Kitts & Nevis Pick 4 Results (LotteryGuru)"},

    {"iso2": "LC", "key": "lc_super_6", "path": "saint-lucia-lottery-results/lc-super-6/lc-super-6-results-history", "title": "Saint Lucia National Lottery Super 6 Results (LotteryGuru)"},
    {"iso2": "LC", "key": "lc_double_daily_grand", "path": "saint-lucia-lottery-results/lc-double-daily-grand/lc-double-daily-grand-results-history", "title": "Saint Lucia National Lottery Double Daily Grand Results (LotteryGuru)"},
    {"iso2": "LC", "key": "lc_power_play", "path": "saint-lucia-lottery-results/lc-power-play/lc-power-play-results-history", "title": "Saint Lucia National Lottery Power Play Results (LotteryGuru)"},
    {"iso2": "LC", "key": "lc_lucky_3", "path": "saint-lucia-lottery-results/lc-lucky-3/lc-lucky-3-results-history", "title": "Saint Lucia National Lottery Lucky 3 Results (LotteryGuru)"},

    {"iso2": "SX", "key": "sx_super_lotto", "path": "sint-maarten-lottery-results/sx-super-lotto/sx-super-lotto-results-history", "title": "Sint Maarten Super Lotto Results (LotteryGuru)"},
    {"iso2": "SX", "key": "sx_lucky_pick", "path": "sint-maarten-lottery-results/sx-lucky-pick/sx-lucky-pick-results-history", "title": "Sint Maarten Lucky Pick Results (LotteryGuru)"},
    {"iso2": "SX", "key": "sx_pick_3", "path": "sint-maarten-lottery-results/sx-pick-3/sx-pick-3-results-history", "title": "Sint Maarten Pick 3 Results (LotteryGuru)"},
    {"iso2": "SX", "key": "sx_pick_4", "path": "sint-maarten-lottery-results/sx-pick-4/sx-pick-4-results-history", "title": "Sint Maarten Pick 4 Results (LotteryGuru)"},

    {"iso2": "VC", "key": "vc_super_6", "path": "saint-vincent-and-the-grenadines-lottery-results/vc-super-6/vc-super-6-results-history", "title": "Saint Vincent & Grenadines Super 6 Results (LotteryGuru)"},
    {"iso2": "VC", "key": "vc_lotto", "path": "saint-vincent-and-the-grenadines-lottery-results/vc-lotto/vc-lotto-results-history", "title": "Saint Vincent & Grenadines Lotto Results (LotteryGuru)"},
    {"iso2": "VC", "key": "vc_3d", "path": "saint-vincent-and-the-grenadines-lottery-results/vc-3d/vc-3d-results-history", "title": "Saint Vincent & Grenadines 3D Results (LotteryGuru)"},
    {"iso2": "VC", "key": "vc_play_4", "path": "saint-vincent-and-the-grenadines-lottery-results/vc-play-4/vc-play-4-results-history", "title": "Saint Vincent & Grenadines Play 4 Results (LotteryGuru)"},

    {"iso2": "VI", "key": "vi_super_lotto", "path": "virgin-islands-lottery-results/vi-super-lotto/vi-super-lotto-results-history", "title": "US Virgin Islands Super Lotto Results (LotteryGuru)"},
    {"iso2": "VI", "key": "vi_lucky_pick", "path": "virgin-islands-lottery-results/vi-lucky-pick/vi-lucky-pick-results-history", "title": "US Virgin Islands Lucky Pick Results (LotteryGuru)"},
    {"iso2": "VI", "key": "vi_pick_4", "path": "virgin-islands-lottery-results/vi-pick-4/vi-pick-4-results-history", "title": "US Virgin Islands Pick 4 Results (LotteryGuru)"},
]

MAX_PAGES_FLAGSHIP = 12
MAX_PAGES_DAILY = 6
DAILY_HINTS = ("pick_3", "pick_4", "pick_2", "cash_4", "play_4", "3d", "4d", "keno", "big_4", "lucky_3", "daily_3", "pega_3", "korsou")


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers.update(HEADERS)
    adapter = HTTPAdapter(pool_connections=4, pool_maxsize=4)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def parse_lg_page(html: str) -> tuple[list[dict[str, Any]], int]:
    soup = BeautifulSoup(html, "html.parser")
    max_p = 1
    for a in soup.select("a.pagination-link"):
        t = a.get_text(strip=True)
        if t.isdigit():
            max_p = max(max_p, int(t))

    entries: list[dict[str, Any]] = []
    for line in soup.select(".lg-line"):
        dt_el = line.select_one(".lg-date.has-text-right")
        if not dt_el:
            continue
        date_str = dt_el.get_text(" ", strip=True)
        day_el = line.select_one(".lg-day")
        day_str = day_el.get_text(" ", strip=True) if day_el else ""
        groups = []
        for ul in line.select("ul"):
            lis = ul.select("li")
            if not lis:
                continue
            balls = []
            for li in lis:
                val = li.get_text(strip=True)
                cls = li.get("class") or []
                balls.append({"val": val, "rev": ("lg-reversed" in cls)})
            groups.append(balls)
        if not groups:
            continue
        jp_el = line.select_one(".lg-jackpot, .lg-prize")
        jp_txt = jp_el.get_text(" ", strip=True) if jp_el else ""
        entries.append({"date_str": date_str, "day": day_str, "groups": groups, "extra_text": jp_txt})
    return entries, max_p


def fetch_game(sess: requests.Session, item: dict[str, Any]) -> dict[str, Any]:
    key = item["key"]
    base_url = f"https://lotteryguru.com/{item['path']}"
    dest = RAW_DIR / f"{key}.json.gz"
    cap = MAX_PAGES_DAILY if any(h in key for h in DAILY_HINTS) else MAX_PAGES_FLAGSHIP

    if dest.exists() and dest.stat().st_size > 200:
        with gzip.open(dest, "rt", encoding="utf-8") as f:
            data = json.load(f)
        tot = int(data.get("total_pages", 1) or 1)
        got = int(data.get("pages_fetched", 0) or 0)
        if (got >= min(tot, cap) or got >= 6) and data.get("entry_count", 0) > 0:
            print(f"  [CACHED] {item['iso2']} {key:24s} ({data.get('entry_count', 0):4d} blocks, {got}/{tot} pgs)", flush=True)
            return {
                "source_id": f"{AGENT_SLUG}_lg_{key}",
                "iso2": item["iso2"],
                "key": key,
                "title": item["title"],
                "url": base_url,
                "status": "ok",
                "local_path": str(dest.relative_to(REPO_ROOT)),
                "file_bytes": dest.stat().st_size,
                "sha256": sha256_file(dest),
                "accessed_at": data.get("accessed_at", utc_now_iso()),
                "license_or_terms": "Official Public Draw Results (Facts) via LotteryGuru",
                "zenodo_tier": "public_facts_only",
                "notes": f"{data.get('entry_count', 0)} date blocks across {got}/{tot} pages.",
            }

    def get_page(p: int) -> tuple[int, list[dict[str, Any]], int]:
        url = base_url if p == 1 else f"{base_url}?page={p}"
        for att in range(1, 6):
            try:
                time.sleep(0.18 if att == 1 else 1.5 * att)
                r = sess.get(url, timeout=20)
                if r.status_code == 200 and "<title>Oh no!</title>" not in r.text and "Too Many Requests" not in r.text:
                    entries, mp = parse_lg_page(r.text)
                    if entries or p > 1:
                        return p, entries, mp
                if r.status_code == 404:
                    return p, [], 1
            except Exception:
                pass
        return p, [], 1

    _, p1_entries, total_pages = get_page(1)
    pages_to_fetch = min(total_pages, cap)
    pages_map: dict[int, list[dict[str, Any]]] = {}
    if p1_entries:
        pages_map[1] = p1_entries

    if p1_entries and pages_to_fetch > 1:
        for p in range(2, pages_to_fetch + 1):
            _, ents, _ = get_page(p)
            if ents:
                pages_map[p] = ents
            else:
                # brief pause on rate limit hiccup and one more retry
                time.sleep(2.5)
                _, ents2, _ = get_page(p)
                if ents2:
                    pages_map[p] = ents2

    all_entries: list[dict[str, Any]] = []
    for p in sorted(pages_map):
        all_entries.extend(pages_map[p])

    if not all_entries:
        print(f"  [EMPTY]  {item['iso2']} {key:24s} (0 blocks)", flush=True)
        return {"source_id": f"{AGENT_SLUG}_lg_{key}", "iso2": item["iso2"], "key": key, "status": "empty"}

    payload = {
        "iso2": item["iso2"],
        "key": key,
        "url": base_url,
        "accessed_at": utc_now_iso(),
        "total_pages": total_pages,
        "pages_fetched": len(pages_map),
        "entry_count": len(all_entries),
        "entries": all_entries,
    }
    with gzip.open(dest, "wt", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)

    print(
        f"  [OK]     {item['iso2']} {key:24s}: {len(all_entries):4d} blocks ({len(pages_map):2d}/{total_pages:2d} pgs, {dest.stat().st_size:,} B)",
        flush=True,
    )
    return {
        "source_id": f"{AGENT_SLUG}_lg_{key}",
        "iso2": item["iso2"],
        "key": key,
        "title": item["title"],
        "url": base_url,
        "status": "ok",
        "local_path": str(dest.relative_to(REPO_ROOT)),
        "file_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
        "accessed_at": payload["accessed_at"],
        "license_or_terms": "Official Public Draw Results (Facts) via LotteryGuru",
        "zenodo_tier": "public_facts_only",
        "notes": f"{len(all_entries)} date blocks across {len(pages_map)}/{total_pages} pages.",
    }


def main() -> None:
    t0 = time.time()
    print(f"=== Step 1: Fetching {len(GAMES)} games across {len({g['iso2'] for g in GAMES})} countries from LotteryGuru (polite sequential pacing) ===", flush=True)
    sess = make_session()
    results: list[dict[str, Any]] = []
    for idx, item in enumerate(GAMES, 1):
        res = fetch_game(sess, item)
        results.append(res)
        if idx % 10 == 0:
            ok_so_far = [r for r in results if r.get("status") == "ok"]
            (RAW_DIR / "_meta_lotteryguru.json").write_text(json.dumps(ok_so_far, indent=2, ensure_ascii=False), encoding="utf-8")

    results.sort(key=lambda r: (r.get("iso2", ""), r.get("key", "")))
    ok = [r for r in results if r.get("status") == "ok"]
    meta_path = RAW_DIR / "_meta_lotteryguru.json"
    meta_path.write_text(json.dumps(ok, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"\nDone Step 1 in {time.time() - t0:.1f}s: {len(ok)}/{len(GAMES)} games OK across {len({r['iso2'] for r in ok})} countries -> {meta_path}",
        flush=True,
    )


if __name__ == "__main__":
    main()
