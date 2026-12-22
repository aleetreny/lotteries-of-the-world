"""Download multi-decade US state draw archives from LotteryCorner across 18 US states
(including 12 brand-new US states with zero draws in Wave 1/Wave 2!).

Uses polite concurrency (5 workers + 0.15s pacing + thread-local keep-alive Sessions)
to maintain fast ~0.15s/page throughput without tripping upstream burst throttling.
Strictly writes raw files into data/raw/agent_w3_global_draws_deepening_a/us_lc/.
"""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import DATA_RAW, sha256_file, utc_now_iso

AGENT_SLUG = "agent_w3_global_draws_deepening_a"
RAW_DIR = DATA_RAW / AGENT_SLUG / "us_lc"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Accept-Encoding": "gzip, deflate",
}

_THREAD_LOCAL = threading.local()


def get_session() -> requests.Session:
    s = getattr(_THREAD_LOCAL, "session", None)
    if s is None:
        s = requests.Session()
        s.headers.update(HEADERS)
        _THREAD_LOCAL.session = s
    return s


def fetch_html(url: str, timeout: int = 25) -> str:
    s = get_session()
    for attempt in range(1, 4):
        try:
            time.sleep(0.15 if attempt == 1 else 2.5 * attempt)
            r = s.get(url, timeout=timeout)
            if r.status_code == 404:
                return ""
            if r.status_code in (429, 502, 503, 504):
                time.sleep(3.0 * attempt)
                continue
            r.raise_for_status()
            return r.text
        except Exception:
            if attempt == 3:
                return ""
            time.sleep(2.0 * attempt)
    return ""


def parse_lotterycorner_year(html: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not html or 'class="lgh-row"' not in html:
        return rows
    parts = re.split(r'<li class="lgh-row"[^>]*>', html)[1:]
    for raw_block in parts:
        end_idx = raw_block.find("</ul></div></div>")
        block = raw_block[: end_idx + 17] if end_idx != -1 else raw_block[:3000]
        tm = re.search(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"', block, re.I)
        if not tm:
            continue
        iso_date = tm.group(1)
        main_balls: list[int] = []
        bonus_balls: list[int] = []
        extra_info: dict[str, Any] = {}
        for btype, val in re.findall(
            r'<li[^>]*data-ball="([^"]*)"[^>]*>\s*(?:<span[^>]*>)?\s*([^<]+?)\s*(?:</span>)?\s*</li>',
            block,
            re.S | re.I,
        ):
            v = val.strip()
            b_l = btype.lower()
            if not re.fullmatch(r"\d+", v):
                extra_info[b_l] = v
                continue
            n = int(v)
            if b_l == "standard":
                main_balls.append(n)
            elif any(k in b_l for k in ("multi", "xtra", "play", "doubler", "fireball", "wild", "sum")):
                extra_info[b_l] = n
            else:
                bonus_balls.append(n)
        if not main_balls:
            continue
        rec: dict[str, Any] = {"draw_date": iso_date, "main": main_balls, "bonus": bonus_balls}
        if extra_info:
            rec["extra"] = extra_info
        rows.append(rec)
    return rows


# 58 high-priority & multi-decade US state draw series across 18 US states (12 brand-new states!)
LC_SPECS: list[tuple[str, str, str, str, int, int]] = [
    # --- PENNSYLVANIA (ALREADY CACHED!) ---
    ("w3a_pa_pick4_eve", "pa_pick4_evening.json", "Pennsylvania Lottery — Pick 4 Evening (1980-2026)", "pa/pick-4-evening", 1980, 2026),
    ("w3a_pa_pick4_mid", "pa_pick4_midday.json", "Pennsylvania Lottery — Pick 4 Midday (2003-2026)", "pa/pick-4-midday", 2003, 2026),
    ("w3a_pa_pick3_mid", "pa_pick3_midday.json", "Pennsylvania Lottery — Pick 3 Midday (2003-2026, expands Wave-2 Evening)", "pa/pick-3-midday", 2003, 2026),
    ("w3a_pa_treasure_hunt", "pa_treasure_hunt.json", "Pennsylvania Lottery — Treasure Hunt 5/30 (2007-2026)", "pa/treasure-hunt", 2007, 2026),
    ("w3a_pa_pick5_eve", "pa_pick5_evening.json", "Pennsylvania Lottery — Pick 5 Evening (2008-2026)", "pa/pick-5-evening", 2008, 2026),
    ("w3a_pa_pick5_mid", "pa_pick5_midday.json", "Pennsylvania Lottery — Pick 5 Midday (2008-2026)", "pa/pick-5-midday", 2008, 2026),
    ("w3a_pa_pick2_eve", "pa_pick2_evening.json", "Pennsylvania Lottery — Pick 2 Evening (2015-2026)", "pa/pick-2-evening", 2015, 2026),
    ("w3a_pa_pick2_mid", "pa_pick2_midday.json", "Pennsylvania Lottery — Pick 2 Midday (2015-2026)", "pa/pick-2-midday", 2015, 2026),

    # --- CALIFORNIA (ALREADY CACHED!) ---
    ("w3a_ca_daily3_eve", "ca_daily3_evening.json", "California Lottery — Daily 3 Evening (1992-2026)", "ca/daily-3-evening", 1992, 2026),
    ("w3a_ca_daily3_mid", "ca_daily3_midday.json", "California Lottery — Daily 3 Midday (2002-2026)", "ca/daily-3-midday", 2002, 2026),
    ("w3a_ca_daily4", "ca_daily4.json", "California Lottery — Daily 4 (2008-2026)", "ca/daily-4", 2008, 2026),

    # --- GEORGIA (ALREADY CACHED!) ---
    ("w3a_ga_cash3_eve", "ga_cash3_evening.json", "Georgia Lottery — Cash 3 Evening (1993-2026)", "ga/cash-3-evening", 1993, 2026),
    ("w3a_ga_cash3_mid", "ga_cash3_midday.json", "Georgia Lottery — Cash 3 Midday (1998-2026)", "ga/cash-3-midday", 1998, 2026),
    ("w3a_ga_cash3_ngt", "ga_cash3_night.json", "Georgia Lottery — Cash 3 Night (2017-2026)", "ga/cash-3-night", 2017, 2026),
    ("w3a_ga_cash4_eve", "ga_cash4_evening.json", "Georgia Lottery — Cash 4 Evening (1997-2026)", "ga/cash-4-evening", 1997, 2026),
    ("w3a_ga_cash4_mid", "ga_cash4_midday.json", "Georgia Lottery — Cash 4 Midday (2001-2026)", "ga/cash-4-midday", 2001, 2026),
    ("w3a_ga_cash4_ngt", "ga_cash4_night.json", "Georgia Lottery — Cash 4 Night (2001-2026)", "ga/cash-4-night", 2001, 2026),
    ("w3a_ga_jumbo_bucks", "ga_jumbo_bucks_lotto.json", "Georgia Lottery — Jumbo Bucks Lotto (2015-2024, Retired)", "ga/jumbo-bucks-lotto", 2015, 2024),

    # --- MARYLAND (NEW STATE — Multi-Match CACHED!) ---
    ("w3a_md_multi_match", "md_multi_match.json", "Maryland Lottery — Multi-Match 6/43 (2006-2026)", "md/multi-match", 2006, 2026),
    ("w3a_md_bonus_match_5", "md_bonus_match_5.json", "Maryland Lottery — Bonus Match 5 5/39+1 (2002-2026)", "md/bonus-match-5", 2002, 2026),
    ("w3a_md_pick3_eve", "md_pick3_evening.json", "Maryland Lottery — Pick 3 Evening (1976-2026, 51 Years)", "md/pick-3-evening", 1976, 2026),
    ("w3a_md_pick4_eve", "md_pick4_evening.json", "Maryland Lottery — Pick 4 Evening (1983-2026, 44 Years)", "md/pick-4-evening", 1983, 2026),

    # --- INDIANA (NEW STATE) ---
    ("w3a_in_hoosier_lotto", "in_hoosier_lotto.json", "Hoosier Lottery (Indiana) — Hoosier Lotto (1994-2026)", "in/lotto", 1994, 2026),
    ("w3a_in_cash5", "in_cash5.json", "Hoosier Lottery (Indiana) — Cash 5 (2012-2026)", "in/cash-5", 2012, 2026),
    ("w3a_in_daily3_eve", "in_daily3_evening.json", "Hoosier Lottery (Indiana) — Daily 3 Evening (1990-2026)", "in/daily3-evening", 1990, 2026),
    ("w3a_in_daily4_eve", "in_daily4_evening.json", "Hoosier Lottery (Indiana) — Daily 4 Evening (1990-2026)", "in/daily4-evening", 1990, 2026),

    # --- MISSOURI (NEW STATE) ---
    ("w3a_mo_lotto", "mo_lotto.json", "Missouri Lottery — Lotto 6/44 (1998-2025, Retired Oct 2025)", "mo/lotto", 1998, 2025),
    ("w3a_mo_show_me_cash", "mo_show_me_cash.json", "Missouri Lottery — Show Me Cash 5/39 (2008-2026)", "mo/show-me-cash", 2008, 2026),

    # --- OREGON (NEW STATE) ---
    ("w3a_or_megabucks", "or_megabucks.json", "Oregon Lottery — Megabucks 6/48 (1998-2026)", "or/mega-bucks", 1998, 2026),
    ("w3a_or_win_for_life", "or_win_for_life.json", "Oregon Lottery — Win for Life 4/77 (2001-2026)", "or/win-for-life", 2001, 2026),

    # --- WISCONSIN (NEW STATE) ---
    ("w3a_wi_megabucks", "wi_megabucks.json", "Wisconsin Lottery — Megabucks 6/49 (1992-2026)", "wi/megabucks", 1992, 2026),
    ("w3a_wi_badger5", "wi_badger5.json", "Wisconsin Lottery — Badger 5 (2003-2026)", "wi/badger-5", 2003, 2026),
    ("w3a_wi_supercash", "wi_supercash.json", "Wisconsin Lottery — SuperCash! 6/39 (1991-2026)", "wi/super-cash", 1991, 2026),
    ("w3a_wi_aon_eve", "wi_aon_evening.json", "Wisconsin Lottery — All or Nothing Evening 11/22 (2019-2026)", "wi/all-or-nothing-evening", 2019, 2026),
    ("w3a_wi_aon_mid", "wi_aon_midday.json", "Wisconsin Lottery — All or Nothing Midday 11/22 (2020-2026)", "wi/all-or-nothing-midday", 2020, 2026),

    # --- MINNESOTA (NEW STATE) ---
    ("w3a_mn_gopher5", "mn_gopher5.json", "Minnesota Lottery — Gopher 5 5/47 (2005-2026)", "mn/gopher-5", 2005, 2026),
    ("w3a_mn_northstar", "mn_northstar_cash.json", "Minnesota Lottery — Northstar Cash / North 5 (2003-2026)", "mn/north-5", 2003, 2026),
    ("w3a_mn_pick3", "mn_pick3.json", "Minnesota Lottery — Pick 3 (1990-2026)", "mn/pick-3", 1990, 2026),

    # --- ARIZONA (NEW STATE) ---
    ("w3a_az_the_pick", "az_the_pick.json", "Arizona Lottery — The Pick (1984-2026, 43 Years)", "az/the-pick", 1984, 2026),
    ("w3a_az_fantasy5", "az_fantasy5.json", "Arizona Lottery — Fantasy 5 (1991-2026, 36 Years)", "az/fantasy-5", 1991, 2026),
    ("w3a_az_triple_twist", "az_triple_twist.json", "Arizona Lottery — Triple Twist 6/42 (2018-2026)", "az/triple-twist", 2018, 2026),

    # --- CONNECTICUT (NEW STATE) ---
    ("w3a_ct_lotto", "ct_lotto.json", "Connecticut Lottery — Classic Lotto! 6/44 (2000-2026)", "ct/classic-lotto", 2000, 2026),
    ("w3a_ct_cash5", "ct_cash5.json", "Connecticut Lottery — Cash5 5/35 (1999-2026)", "ct/cash-5", 1999, 2026),

    # --- OHIO ---
    ("w3a_oh_pick3_eve", "oh_pick3_evening.json", "Ohio Lottery — Pick 3 Evening (1998-2026)", "oh/pick-3-evening", 1998, 2026),
    ("w3a_oh_pick3_mid", "oh_pick3_midday.json", "Ohio Lottery — Pick 3 Midday (1999-2026)", "oh/pick-3-midday", 1999, 2026),
    ("w3a_oh_pick4_eve", "oh_pick4_evening.json", "Ohio Lottery — Pick 4 Evening (1998-2026)", "oh/pick-4-evening", 1998, 2026),
    ("w3a_oh_pick4_mid", "oh_pick4_midday.json", "Ohio Lottery — Pick 4 Midday (1999-2026)", "oh/pick-4-midday", 1999, 2026),

    # --- ILLINOIS ---
    ("w3a_il_lucky_day_eve", "il_lucky_day_evening.json", "Illinois Lottery — Lucky Day Lotto Evening 5/45 (1988-2026)", "il/lucky-day-lotto-evening", 1988, 2026),
    ("w3a_il_lucky_day_mid", "il_lucky_day_midday.json", "Illinois Lottery — Lucky Day Lotto Midday 5/45 (2013-2026)", "il/lucky-day-lotto-midday", 2013, 2026),
    ("w3a_il_pick3_eve", "il_pick3_evening.json", "Illinois Lottery — Pick 3 Evening (1982-2026)", "il/pick-3-evening", 1982, 2026),
    ("w3a_il_pick4_eve", "il_pick4_evening.json", "Illinois Lottery — Pick 4 Evening (1982-2026)", "il/pick-4-evening", 1982, 2026),

    # --- NEW JERSEY & COLORADO ---
    ("w3a_nj_pick3_eve", "nj_pick3_evening.json", "New Jersey Lottery — Pick-3 Evening (1979-2026, 48 Years)", "nj/pick-3-evening", 1979, 2026),
    ("w3a_nj_pick4_eve", "nj_pick4_evening.json", "New Jersey Lottery — Pick-4 Evening (1977-2026, 50 Years)", "nj/pick-4-evening", 1977, 2026),
    ("w3a_co_cash5", "co_cash5.json", "Colorado Lottery — Cash 5 5/32 (1996-2026)", "co/cash-5", 1996, 2026),

    # --- 4 MORE NEW US STATES (LA, KY, SC, DE) ---
    ("w3a_la_lotto", "la_lotto.json", "Louisiana Lottery — Lotto (1992-2026)", "la/lotto", 1992, 2026),
    ("w3a_la_easy5", "la_easy5.json", "Louisiana Lottery — Easy 5 (2007-2026)", "la/easy-5", 2007, 2026),
    ("w3a_ky_cash_ball", "ky_cash_ball.json", "Kentucky Lottery — Cash Ball 225 (2001-2026)", "ky/cash-ball", 2001, 2026),
    ("w3a_sc_palmetto_cash5", "sc_palmetto_cash5.json", "South Carolina Education Lottery — Palmetto Cash 5 (2005-2026)", "sc/palmetto-cash-5", 2005, 2026),
    ("w3a_de_multi_win_lotto", "de_multi_win_lotto.json", "Delaware Lottery — Multi-Win Lotto 6/35 (2005-2026)", "de/multi-win-lotto", 2005, 2026),
]


def main() -> None:
    t0 = time.time()
    pending = [sp for sp in LC_SPECS if not ((RAW_DIR / sp[1]).exists() and (RAW_DIR / sp[1]).stat().st_size > 1000)]
    print(f"US LC specs: {len(LC_SPECS)} total ({len(LC_SPECS)-len(pending)} cached, {len(pending)} pending)", flush=True)

    with ThreadPoolExecutor(max_workers=5) as ex:
        for idx, (sid, fname, title, slug, y0, y1) in enumerate(pending, 1):
            years = list(range(y0, y1 + 1))
            futs = [ex.submit(fetch_html, f"https://www.lotterycorner.com/{slug}/{y}", 25) for y in years]
            all_rows: list[dict[str, Any]] = []
            for fut in as_completed(futs):
                html = fut.result()
                if html:
                    all_rows.extend(parse_lotterycorner_year(html))
            seen = set()
            dedup = []
            for r in sorted(all_rows, key=lambda x: x["draw_date"]):
                k = (r["draw_date"], tuple(r["main"]), tuple(r.get("bonus", [])))
                if k not in seen:
                    seen.add(k)
                    dedup.append(r)
            out = RAW_DIR / fname
            if dedup:
                out.write_text(
                    json.dumps({"source_id": sid, "url_template": f"https://www.lotterycorner.com/{slug}/{{year}}", "draws": dedup}, ensure_ascii=False),
                    encoding="utf-8",
                )
                print(
                    f"  [{idx:2d}/{len(pending)}] {fname:28s} | {len(dedup):6d} draws "
                    f"({dedup[0]['draw_date']}..{dedup[-1]['draw_date']}) | {time.time()-t0:.0f}s",
                    flush=True,
                )
            else:
                print(f"  [EMPTY] {fname} ({slug})", flush=True)

    registry: list[dict[str, Any]] = []
    for sid, fname, title, slug, y0, y1 in LC_SPECS:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 1000):
            continue
        dedup = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        if not dedup:
            continue
        first_d, last_d = dedup[0]["draw_date"], dedup[-1]["draw_date"]
        registry.append({
            "source_id": sid,
            "title": title,
            "url": f"https://www.lotterycorner.com/{slug}/{y1}",
            "local_path": str(out.relative_to(REPO_ROOT)),
            "sha256": sha256_file(out),
            "file_bytes": out.stat().st_size,
            "accessed_at": utc_now_iso(),
            "license_or_terms": "Public Draw Results (Facts; compiled via LotteryCorner historical archive)",
            "zenodo_tier": "public_facts_only",
            "notes": f"Multi-decade US state yearly archive ({first_d} to {last_d}, {len(dedup)} draws).",
        })

    registry.sort(key=lambda x: x["source_id"])
    reg_path = DATA_RAW / AGENT_SLUG / "_registry_us_lc.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(f"\nUS LC ARCHIVES COMPLETE: {len(registry)}/{len(LC_SPECS)} files, {tot_mb:.2f} MB in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
