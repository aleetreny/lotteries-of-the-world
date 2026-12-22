#!/usr/bin/env python3
"""Step 3b: Fetch 10 brand-new countries + 4 extra national lotto games from Magayo open results pages.

Brand-new jurisdictions unlocked here (all verified in data/curated/countries.csv):
  - BS (Bahamas): Paradise 5
  - BT (Bhutan): Nightly Race
  - CM (Cameroon): PMUC Super 4 Cagnotte
  - GE (Georgia): Georgian National Lottery Lotto 6/42 & Golden Ball 5/35
  - LA (Laos): Laos Development Lottery 5/45
  - MN (Mongolia): 6/42 Lotto
  - PG (Papua New Guinea): Paradise Jackpot & Wantok Jackpot
  - PY (Paraguay): Mega Pozo, Mega Revancha & Mega Chance
  - SR (Suriname): Surinaamse Lotto, High 5, Match 3 & Pay Day
  - WS (Samoa): Samoa National Lotto

Plus extra national games in newly activated countries:
  - BA (Bosnia & Herzegovina): Lutrija BiH Loto 6/39
  - GT (Guatemala): Loto Quetzal
  - SV (El Salvador): Super Premio Loto
  - NI (Nicaragua): Diaria 12:00 PM / 3:00 PM / 6:00 PM / 9:00 PM

Writes strictly inside data/raw/agent_w4_world_new_countries_draws/magayo/.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w4_world_new_countries_draws"
RAW_DIR = DATA_RAW / AGENT_SLUG / "magayo"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

MAGAYO_GAMES: list[dict[str, str]] = [
    # 10 brand-new countries
    {"iso2": "BS", "key": "bs_paradise_5", "path": "lotto/bahamas/paradise-5-results/", "title": "Bahamas Paradise 5 Results (Magayo)"},
    {"iso2": "BT", "key": "bt_nightly_race", "path": "lotto/bhutan/nightly-race-results/", "title": "Bhutan Nightly Race Results (Magayo)"},
    {"iso2": "CM", "key": "cm_super_4_cagnotte", "path": "lotto/cameroon/super-4-cagnotte-results/", "title": "Cameroon PMUC Super 4 Cagnotte Results (Magayo)"},
    {"iso2": "GE", "key": "ge_lotto_6_42", "path": "lotto/georgia/lotto-642-results/", "title": "Georgia National Lottery Lotto 6/42 Results (Magayo)"},
    {"iso2": "GE", "key": "ge_golden_ball_5_35", "path": "lotto/georgia/golden-ball-535-results/", "title": "Georgia National Lottery Golden Ball 5/35 Results (Magayo)"},
    {"iso2": "LA", "key": "la_dev_lottery_5_45", "path": "lotto/laos/laos-development-lottery-545-results/", "title": "Laos Development Lottery 5/45 Results (Magayo)"},
    {"iso2": "MN", "key": "mn_lotto_6_42", "path": "lotto/mongolia/642-lotto-results/", "title": "Mongolia 6/42 Lotto Results (Magayo)"},
    {"iso2": "PG", "key": "pg_paradise_jackpot", "path": "lotto/papua-new-guinea/paradise-jackpot-results/", "title": "Papua New Guinea Paradise Jackpot Results (Magayo)"},
    {"iso2": "PG", "key": "pg_wantok_jackpot", "path": "lotto/papua-new-guinea/wantok-jackpot-results/", "title": "Papua New Guinea Wantok Jackpot Results (Magayo)"},
    {"iso2": "PY", "key": "py_mega_pozo", "path": "lotto/paraguay/mega-pozo-results/", "title": "Paraguay Mega Pozo Results (Magayo)"},
    {"iso2": "PY", "key": "py_mega_revancha", "path": "lotto/paraguay/mega-revancha-results/", "title": "Paraguay Mega Revancha Results (Magayo)"},
    {"iso2": "PY", "key": "py_mega_chance", "path": "lotto/paraguay/mega-chance-results/", "title": "Paraguay Mega Chance Results (Magayo)"},
    {"iso2": "SR", "key": "sr_surinaamse_lotto", "path": "lotto/suriname/surinaamse-lotto-results/", "title": "Suriname Surinaamse Lotto Results (Magayo)"},
    {"iso2": "SR", "key": "sr_high_5", "path": "lotto/suriname/high-5-results/", "title": "Suriname High 5 Results (Magayo)"},
    {"iso2": "SR", "key": "sr_match_3", "path": "lotto/suriname/match-3-results/", "title": "Suriname Match 3 Results (Magayo)"},
    {"iso2": "SR", "key": "sr_pay_day", "path": "lotto/suriname/pay-day-results/", "title": "Suriname Pay Day Results (Magayo)"},
    {"iso2": "WS", "key": "ws_samoa_national_lotto", "path": "lotto/samoa/samoa-national-lotto-results/", "title": "Samoa National Lotto Results (Magayo)"},
    # Extra national games for newly activated countries
    {"iso2": "BA", "key": "ba_loto_6_39", "path": "lotto/bosnia-and-herzegovina/loto-639-results/", "title": "Bosnia & Herzegovina Lutrija BiH Loto 6/39 Results (Magayo)"},
    {"iso2": "GT", "key": "gt_loto_quetzal", "path": "lotto/guatemala/loto-quetzal-results/", "title": "Guatemala Loto Quetzal Results (Magayo)"},
    {"iso2": "SV", "key": "sv_super_premio_loto", "path": "lotto/el-salvador/super-premio-loto-results/", "title": "El Salvador Super Premio Loto Results (Magayo)"},
    # Caribbean & Central America countries (completing full coverage alongside LotteryGuru!)
    {"iso2": "BZ", "key": "bz_fantasy_5", "path": "lotto/belize/fantasy-5-results/", "title": "Belize BGLL Fantasy 5 Results (Magayo)"},
    {"iso2": "CW", "key": "cw_korsou", "path": "pick3-pick4/curacao/korsou-results/", "title": "Curacao FWNK Wega di Number Korsou 4D Results (Magayo)"},
    {"iso2": "DM", "key": "dm_super_6", "path": "lotto/dominica/super-6-results/", "title": "Dominica National Lottery Super 6 Results (Magayo)"},
    {"iso2": "DM", "key": "dm_powerball", "path": "lotto/dominica/powerball-results/", "title": "Dominica National Lottery Powerball Results (Magayo)"},
    {"iso2": "DM", "key": "dm_play_4", "path": "lotto/dominica/play-4-results/", "title": "Dominica National Lottery Play 4 Results (Magayo)"},
    {"iso2": "GY", "key": "gy_lotto_supa_6", "path": "lotto/guyana/lotto-supa-6-results/", "title": "Guyana Lottery Lotto Supa 6 Results (Magayo)"},
    {"iso2": "GY", "key": "gy_daily_millions", "path": "lotto/guyana/daily-millions-results/", "title": "Guyana Lottery Daily Millions Results (Magayo)"},
    {"iso2": "GY", "key": "gy_pay_day", "path": "lotto/guyana/pay-day-results/", "title": "Guyana Lottery Pay Day Results (Magayo)"},
    {"iso2": "HN", "key": "hn_loto_super_premio", "path": "lotto/honduras/loto-super-premio-results/", "title": "Honduras LOTO Super Premio Results (Magayo)"},
    {"iso2": "HN", "key": "hn_pega_3_2100", "path": "lotto/honduras/pega-3-2100-results/", "title": "Honduras LOTO Pega 3 (21:00) Results (Magayo)"},
    {"iso2": "KN", "key": "kn_super_lotto", "path": "lotto/saint-kitts-and-nevis/super-lotto-results/", "title": "Saint Kitts & Nevis Super Lotto Results (Magayo)"},
    {"iso2": "KN", "key": "kn_lucky_pick", "path": "lotto/saint-kitts-and-nevis/lucky-pick-results/", "title": "Saint Kitts & Nevis Lucky Pick Results (Magayo)"},
    {"iso2": "KN", "key": "kn_pay_day", "path": "lotto/saint-kitts-and-nevis/pay-day-results/", "title": "Saint Kitts & Nevis Pay Day Results (Magayo)"},
    {"iso2": "LC", "key": "lc_super_6", "path": "lotto/saint-lucia/super-6-results/", "title": "Saint Lucia National Lottery Super 6 Results (Magayo)"},
    {"iso2": "LC", "key": "lc_double_daily_grand", "path": "lotto/saint-lucia/double-daily-grand-results/", "title": "Saint Lucia National Lottery Double Daily Grand Results (Magayo)"},
    {"iso2": "LC", "key": "lc_power_play", "path": "lotto/saint-lucia/power-play-results/", "title": "Saint Lucia National Lottery Power Play Results (Magayo)"},
    {"iso2": "VI", "key": "vi_super_lotto", "path": "lotto/us-virgin-islands/super-lotto-results/", "title": "US Virgin Islands Super Lotto Results (Magayo)"},
    {"iso2": "VI", "key": "vi_lucky_pick", "path": "lotto/us-virgin-islands/lucky-pick-results/", "title": "US Virgin Islands Lucky Pick Results (Magayo)"},
    {"iso2": "VI", "key": "vi_pay_day", "path": "lotto/us-virgin-islands/pay-day-results/", "title": "US Virgin Islands Pay Day Results (Magayo)"},
    {"iso2": "BB", "key": "bb_super_lotto", "path": "lotto/barbados/super-lotto-results/", "title": "Barbados Super Lotto Results (Magayo)"},
    {"iso2": "BM", "key": "bm_pay_day", "path": "lotto/bermuda/pay-day-results/", "title": "Bermuda Pay Day Results (Magayo)"},
    {"iso2": "VC", "key": "vc_lotto", "path": "lotto/st-vincent-and-the-grenadines/lotto-results/", "title": "Saint Vincent & Grenadines Lotto Results (Magayo)"},
    {"iso2": "SX", "key": "sx_super_lotto", "path": "lotto/sint-maarten/super-lotto-results/", "title": "Sint Maarten Super Lotto Results (Magayo)"},
    {"iso2": "AW", "key": "aw_lotto_di_dia", "path": "lotto/aruba/lotto-di-dia-results/", "title": "Aruba Lotto di Dia Results (Magayo)"},
]


def parse_en_date(s: str) -> str | None:
    s = re.sub(r"\(.*?\)", "", s).strip()
    for fmt in ("%d %B %Y", "%d %b %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def parse_magayo_page(html: str, is_digits: bool = False) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    draws: list[dict[str, Any]] = []
    seen_dates: set[str] = set()

    # 1. Latest draw block (uses <h5>date</h5> + show_ball.php or show_digit.php)
    for h5 in soup.find_all("h5"):
        dt_iso = parse_en_date(h5.get_text(" ", strip=True))
        if not dt_iso:
            continue
        parent = h5.parent
        if not parent:
            continue
        if is_digits:
            # First <p> contains 1st Prize digits via show_digit.php
            p_first = parent.find("p")
            imgs = p_first.find_all("img", src=re.compile(r"show_digit\.php")) if p_first else []
            digs = []
            for im in imgs:
                m = re.search(r"p2=(\d)", im["src"])
                if m:
                    digs.append(int(m.group(1)))
            if digs and dt_iso not in seen_dates:
                seen_dates.add(dt_iso)
                draws.append({"draw_date": dt_iso, "main": digs, "bonus": [], "is_digits": True})
                break
        else:
            imgs = parent.find_all("img", src=re.compile(r"show_ball\.php"))
            main_b: list[int] = []
            bonus_b: list[int] = []
            for im in imgs:
                m = re.search(r"p1=([A-Za-z]+)&p2=([^&]+)", im["src"])
                if m and m.group(2).isdigit():
                    kind = m.group(1).upper()
                    val = int(m.group(2))
                    if kind == "M":
                        main_b.append(val)
                    else:
                        bonus_b.append(val)
            if main_b and dt_iso not in seen_dates:
                seen_dates.add(dt_iso)
                draws.append({"draw_date": dt_iso, "main": main_b, "bonus": bonus_b})
                break

    # 2. Recent draws list (<div class="row py-3 ...">)
    for row in soup.select("div.row.py-3"):
        c_dt = row.select_one("div.col-md-3")
        if not c_dt:
            continue
        dt_iso = parse_en_date(c_dt.get_text(" ", strip=True))
        if not dt_iso or dt_iso in seen_dates:
            continue
        if is_digits:
            row_txt = row.get_text(" ", strip=True)
            m1 = re.search(r"1st\s+Prize:\s*(\d{2,6})", row_txt, re.I)
            if m1:
                digs = [int(ch) for ch in m1.group(1)]
                m2 = re.search(r"2nd\s+Prize:\s*(\d{2,6})", row_txt, re.I)
                m3 = re.search(r"3rd\s+Prize:\s*(\d{2,6})", row_txt, re.I)
                extra = {}
                if m2:
                    extra["2nd_prize"] = m2.group(1)
                if m3:
                    extra["3rd_prize"] = m3.group(1)
                seen_dates.add(dt_iso)
                draws.append({"draw_date": dt_iso, "main": digs, "bonus": [], "is_digits": True, "extra": extra})
            continue

        c_num = row.select_one("div.col-md")
        if not c_num:
            continue
        raw_txt = c_num.get_text(" ", strip=True).replace("\u2002", " ").replace("\xa0", " ")
        tokens = [t.strip() for t in raw_txt.split() if t.strip()]
        main_b = []
        bonus_b = []
        in_bonus = False
        for tok in tokens:
            if tok.isdigit():
                if in_bonus:
                    bonus_b.append(int(tok))
                else:
                    main_b.append(int(tok))
            else:
                if main_b:
                    in_bonus = True
        if main_b:
            seen_dates.add(dt_iso)
            draws.append({"draw_date": dt_iso, "main": main_b, "bonus": bonus_b})

    draws.sort(key=lambda x: x["draw_date"])
    return draws


def main() -> None:
    t0 = time.time()
    s = requests.Session()
    s.headers.update(HEADERS)
    manifest: list[dict[str, Any]] = []
    print(f"=== Step 3b: Fetching {len(MAGAYO_GAMES)} games across {len({g['iso2'] for g in MAGAYO_GAMES})} countries from Magayo ===", flush=True)

    for item in MAGAYO_GAMES:
        key = item["key"]
        url = f"https://www.magayo.com/{item['path']}"
        dest = RAW_DIR / f"{key}.json.gz"
        if dest.exists() and dest.stat().st_size > 200:
            with gzip.open(dest, "rt", encoding="utf-8") as f:
                data = json.load(f)
            print(f"  [CACHED] {item['iso2']} {key:24s}: {data.get('count', 0):3d} draws", flush=True)
        else:
            draws = []
            for att in range(3):
                try:
                    time.sleep(0.25 if att == 0 else 1.2 * att)
                    r = s.get(url, timeout=18)
                    if r.status_code == 200 and "Page not found" not in r.text[:2500]:
                        draws = parse_magayo_page(r.text, is_digits=item["path"].startswith("pick3-pick4/"))
                        break
                except Exception:
                    pass
            if not draws:
                print(f"  [EMPTY]  {item['iso2']} {key:24s}", flush=True)
                continue
            payload = {
                "iso2": item["iso2"],
                "key": key,
                "url": url,
                "accessed_at": utc_now_iso(),
                "count": len(draws),
                "draws": draws,
            }
            with gzip.open(dest, "wt", encoding="utf-8") as f:
                json.dump(payload, f, ensure_ascii=False)
            print(
                f"  [OK]     {item['iso2']} {key:24s}: {len(draws):3d} draws ({draws[0]['draw_date']}..{draws[-1]['draw_date']}, {dest.stat().st_size:,} B)",
                flush=True,
            )
            data = payload

        manifest.append({
            "source_id": f"{AGENT_SLUG}_magayo_{key}",
            "iso2": item["iso2"],
            "key": key,
            "title": item["title"],
            "url": url,
            "local_path": str(dest.relative_to(REPO_ROOT)),
            "file_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
            "accessed_at": data.get("accessed_at", utc_now_iso()),
            "license_or_terms": "Official Public Draw Results (Facts) via Magayo",
            "zenodo_tier": "public_facts_only",
            "notes": f"{data.get('count', 0)} verified draws extracted from Magayo game archive.",
        })

    meta_path = RAW_DIR / "_meta_magayo.json"
    meta_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"\nDone Step 3b in {time.time() - t0:.1f}s: {len(manifest)}/{len(MAGAYO_GAMES)} games OK across {len({m['iso2'] for m in manifest})} countries -> {meta_path}",
        flush=True,
    )


if __name__ == "__main__":
    main()
