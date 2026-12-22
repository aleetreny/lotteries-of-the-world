"""Download multi-decade US state draw archives from LotteryCorner across ALL 19 missing US
lottery jurisdictions (completing 46/46 active US lottery states + DC = 100%) PLUS 32 high-volume
brand-new games in existing US states and 2 MUSL national games (82 brand-new games total, 139 series).

Improved HTML parser strips screen-reader spans (<span class="lcp-vh">...</span>) before reading
ball values so every bonus/Mega/Cash/Star/Extra ball is captured verbatim alongside standard balls.
Strictly writes raw files into data/raw/agent_w4_all_50_us_states_complete/us_lc/.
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

AGENT_SLUG = "agent_w4_all_50_us_states_complete"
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
    for attempt in range(1, 5):
        try:
            time.sleep(0.12 if attempt == 1 else 2.5 * attempt)
            r = s.get(url, timeout=timeout)
            if r.status_code == 404:
                return ""
            if r.status_code in (429, 502, 503, 504):
                time.sleep(3.5 * attempt)
                continue
            r.raise_for_status()
            return r.text
        except Exception:
            if attempt == 4:
                return ""
            time.sleep(2.5 * attempt)
    return ""


_RE_VH = re.compile(r'<span[^>]*class="[^"]*lcp-vh[^"]*"[^>]*>.*?</span>', re.S | re.I)
_RE_TAGS = re.compile(r"<[^>]+>")
_RE_BALL_LI = re.compile(r'<li[^>]*data-ball="([^"]*)"[^>]*>(.*?)</li>', re.S | re.I)
_RE_TIME = re.compile(r'<time[^>]*dateTime="(\d{4}-\d{2}-\d{2})"', re.I)


def parse_lotterycorner_year(html: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not html or 'class="lgh-row"' not in html:
        return rows
    parts = re.split(r'<li class="lgh-row"[^>]*>', html)[1:]
    for raw_block in parts:
        end_idx = raw_block.find("</ul></div></div>")
        block = raw_block[: end_idx + 17] if end_idx != -1 else raw_block[:3500]
        tm = _RE_TIME.search(block)
        if not tm:
            continue
        iso_date = tm.group(1)
        main_balls: list[int] = []
        bonus_balls: list[int] = []
        extra_info: dict[str, Any] = {}
        for btype, inner in _RE_BALL_LI.findall(block):
            vh_label = ""
            vh_m = _RE_VH.search(inner)
            if vh_m:
                vh_label = _RE_TAGS.sub("", vh_m.group(0)).strip()
            cleaned = _RE_TAGS.sub("", _RE_VH.sub("", inner)).strip()
            b_l = btype.lower().strip()
            if not re.fullmatch(r"\d+", cleaned):
                if cleaned:
                    extra_info[b_l or vh_label.lower() or "extra"] = cleaned
                continue
            n = int(cleaned)
            if b_l == "standard":
                main_balls.append(n)
            elif any(
                k in b_l or k in vh_label.lower()
                for k in ("multi", "xtra", "play", "doubler", "fireball", "wild", "sum", "all star", "all-star", "power play", "megaplier")
            ):
                key = b_l if b_l not in ("", "bonus") else vh_label.lower().replace(" ", "_")
                extra_info[key] = n
            else:
                bonus_balls.append(n)
        if not main_balls:
            continue
        rec: dict[str, Any] = {"draw_date": iso_date, "main": main_balls, "bonus": bonus_balls}
        if extra_info:
            rec["extra"] = extra_info
        rows.append(rec)
    return rows


# 139 verified LotteryCorner yearly draw archives spanning 82 brand-new US games
# (100% of all 19 previously missing US jurisdictions + 2 MUSL + 18 existing US states)
LC_SPECS: list[tuple[str, str, str, str, int, int]] = [
    # ======================== 19 MISSING US JURISDICTIONS ========================
    # 1. ARKANSAS (AR)
    ("w4_ar_nsj", "ar_natural_state_jackpot.json", "Arkansas Scholarship Lottery — Natural State Jackpot (2012-2026)", "ar/natural-state-jackpot", 2012, 2026),
    ("w4_ar_lotto", "ar_lotto.json", "Arkansas Scholarship Lottery — LOTTO (2022-2026)", "ar/lotto", 2022, 2026),
    ("w4_ar_cash3_eve", "ar_cash3_evening.json", "Arkansas Scholarship Lottery — Cash 3 Evening (2009-2026)", "ar/cash-3-evening", 2009, 2026),
    ("w4_ar_cash3_mid", "ar_cash3_midday.json", "Arkansas Scholarship Lottery — Cash 3 Midday (2009-2026)", "ar/cash-3-midday", 2009, 2026),
    ("w4_ar_cash4_eve", "ar_cash4_evening.json", "Arkansas Scholarship Lottery — Cash 4 Evening (2010-2026)", "ar/cash-4-evening", 2010, 2026),
    ("w4_ar_cash4_mid", "ar_cash4_midday.json", "Arkansas Scholarship Lottery — Cash 4 Midday (2010-2026)", "ar/cash-4-midday", 2010, 2026),

    # 2. DISTRICT OF COLUMBIA (DC)
    ("w4_dc_2_eve", "dc_2_evening.json", "DC Lottery — DC 2 Evening (2018-2026)", "dc/dc-2-evening", 2018, 2026),
    ("w4_dc_2_mid", "dc_2_midday.json", "DC Lottery — DC 2 Midday (2018-2026)", "dc/dc-2-midday", 2018, 2026),
    ("w4_dc_3_eve", "dc_3_evening.json", "DC Lottery — DC 3 Evening (1983-2026, 44 Years)", "dc/dc-3-evening", 1983, 2026),
    ("w4_dc_3_mid", "dc_3_midday.json", "DC Lottery — DC 3 Midday (1992-2026, 35 Years)", "dc/dc-3-midday", 1992, 2026),
    ("w4_dc_4_eve", "dc_4_evening.json", "DC Lottery — DC 4 Evening (1985-2026, 42 Years)", "dc/dc-4-evening", 1985, 2026),
    ("w4_dc_4_mid", "dc_4_midday.json", "DC Lottery — DC 4 Midday (1992-2026, 35 Years)", "dc/dc-4-midday", 1992, 2026),
    ("w4_dc_5_eve", "dc_5_evening.json", "DC Lottery — DC 5 Evening (2009-2026)", "dc/dc-5-evening", 2009, 2026),
    ("w4_dc_5_mid", "dc_5_midday.json", "DC Lottery — DC 5 Midday (2009-2026)", "dc/dc-5-midday", 2009, 2026),

    # 3. IDAHO (ID)
    ("w4_id_cash", "id_idaho_cash.json", "Idaho Lottery — Idaho Cash (2017-2026)", "id/idaho-cash", 2017, 2026),
    ("w4_id_weekly_grand", "id_weekly_grand.json", "Idaho Lottery — Weekly Grand (2011-2024, Retired)", "id/weekly-grand", 2011, 2024),
    ("w4_id_5star", "id_5_star_draw.json", "Idaho Lottery — 5 Star Draw (2019-2025, Retired)", "id/5-star-draw", 2019, 2025),
    ("w4_id_pick3_day", "id_pick3_day.json", "Idaho Lottery — Pick 3 Day (2010-2026)", "id/pick-3-day", 2010, 2026),
    ("w4_id_pick3_ngt", "id_pick3_night.json", "Idaho Lottery — Pick 3 Night (2001-2026)", "id/pick-3-night", 2001, 2026),
    ("w4_id_pick4_day", "id_pick4_day.json", "Idaho Lottery — Pick 4 Day (2021-2026)", "id/pick-4-day", 2021, 2026),
    ("w4_id_pick4_ngt", "id_pick4_night.json", "Idaho Lottery — Pick 4 Night (2021-2026)", "id/pick-4-night", 2021, 2026),

    # 4. IOWA (IA)
    ("w4_ia_pick3_eve", "ia_pick3_evening.json", "Iowa Lottery — Pick 3 Evening (1998-2026)", "ia/pick-3-evening", 1998, 2026),
    ("w4_ia_pick3_mid", "ia_pick3_midday.json", "Iowa Lottery — Pick 3 Midday (2003-2026)", "ia/pick-3-midday", 2003, 2026),
    ("w4_ia_pick4_eve", "ia_pick4_evening.json", "Iowa Lottery — Pick 4 Evening (2003-2026)", "ia/pick-4-evening", 2003, 2026),
    ("w4_ia_pick4_mid", "ia_pick4_midday.json", "Iowa Lottery — Pick 4 Midday (2003-2026)", "ia/pick-4-midday", 2003, 2026),

    # 5. KANSAS (KS)
    ("w4_ks_super_cash", "ks_super_cash.json", "Kansas Lottery — Super Kansas Cash (2002-2026)", "ks/super-cash", 2002, 2026),
    ("w4_ks_pick3_mid", "ks_pick3_midday.json", "Kansas Lottery — Pick 3 Midday/Daily (1998-2026)", "ks/pick-3", 1998, 2026),
    ("w4_ks_pick3_eve", "ks_pick3_evening.json", "Kansas Lottery — Pick 3 Evening (2001-2026)", "ks/pick-3-evening", 2001, 2026),

    # 6. MAINE (ME — State-exclusive Cash Pop)
    ("w4_me_cp_eb", "me_cash_pop_early_bird.json", "Maine Lottery — Cash Pop Early Bird (2024-2026)", "me/cash-pop-early-bird", 2024, 2026),
    ("w4_me_cp_br", "me_cash_pop_brunch.json", "Maine Lottery — Cash Pop Brunch (2024-2026)", "me/cash-pop-brunch", 2024, 2026),
    ("w4_me_cp_mt", "me_cash_pop_matinee.json", "Maine Lottery — Cash Pop Matinee (2024-2026)", "me/cash-pop-matinee", 2024, 2026),
    ("w4_me_cp_st", "me_cash_pop_supper_time.json", "Maine Lottery — Cash Pop Supper Time (2024-2026)", "me/cash-pop-supper-time", 2024, 2026),
    ("w4_me_cp_no", "me_cash_pop_night_owl.json", "Maine Lottery — Cash Pop Night Owl (2024-2026)", "me/cash-pop-night-owl", 2024, 2026),

    # 7. MISSISSIPPI (MS)
    ("w4_ms_match5", "ms_match5.json", "Mississippi Lottery — Match 5 (2021-2026)", "ms/match-5", 2021, 2026),
    ("w4_ms_cash3_eve", "ms_cash3_evening.json", "Mississippi Lottery — Cash 3 Evening (2021-2026)", "ms/cash-3-evening", 2021, 2026),
    ("w4_ms_cash3_mid", "ms_cash3_midday.json", "Mississippi Lottery — Cash 3 Midday (2022-2026)", "ms/cash-3-midday", 2022, 2026),
    ("w4_ms_cash4_eve", "ms_cash4_evening.json", "Mississippi Lottery — Cash 4 Evening (2022-2026)", "ms/cash-4-evening", 2022, 2026),
    ("w4_ms_cash4_mid", "ms_cash4_midday.json", "Mississippi Lottery — Cash 4 Midday (2022-2026)", "ms/cash-4-midday", 2022, 2026),
    ("w4_ms_cp_mid", "ms_cash_pop_midday.json", "Mississippi Lottery — Cash Pop Midday (2022-2026)", "ms/cash-pop-midday", 2022, 2026),
    ("w4_ms_cp_eve", "ms_cash_pop_evening.json", "Mississippi Lottery — Cash Pop Evening (2022-2026)", "ms/cash-pop-evening", 2022, 2026),

    # 8. MONTANA (MT)
    ("w4_mt_cash", "mt_montana_cash.json", "Montana Lottery — Montana Cash (1998-2026)", "mt/montana-cash", 1998, 2026),
    ("w4_mt_big_sky", "mt_big_sky_bonus.json", "Montana Lottery — Big Sky Bonus (2016-2026)", "mt/big-sky-bonus", 2016, 2026),

    # 9. NEBRASKA (NE)
    ("w4_ne_pick5", "ne_pick5.json", "Nebraska Lottery — Pick 5 (2001-2026)", "ne/pick-5", 2001, 2026),
    ("w4_ne_pick3", "ne_pick3.json", "Nebraska Lottery — Pick 3 (2005-2026)", "ne/pick-3", 2005, 2026),
    ("w4_ne_pick4", "ne_pick4.json", "Nebraska Lottery — Pick 4 (2026)", "ne/pick-4", 2026, 2026),

    # 10. NEW HAMPSHIRE (NH — Tri-State Lotto Commission Concord, NH draw host; single attribution)
    ("w4_nh_ts_megabucks", "nh_tristate_megabucks.json", "Tri-State Lotto (NH/ME/VT, Concord NH Host) — Megabucks Plus (2009-2026)", "nh/tri-state-megabucks-plus", 2009, 2026),
    ("w4_nh_ts_pick3_day", "nh_tristate_pick3_day.json", "Tri-State Lotto (NH/ME/VT) — Pick 3 Day (2003-2026)", "nh/tri-state-pick-3-day", 2003, 2026),
    ("w4_nh_ts_pick3_eve", "nh_tristate_pick3_evening.json", "Tri-State Lotto (NH/ME/VT) — Pick 3 Evening (1985-2026, 42 Years)", "nh/tri-state-pick-3-evening", 1985, 2026),
    ("w4_nh_ts_pick4_day", "nh_tristate_pick4_day.json", "Tri-State Lotto (NH/ME/VT) — Pick 4 Day (2003-2026)", "nh/tri-state-pick-4-day", 2003, 2026),
    ("w4_nh_ts_pick4_eve", "nh_tristate_pick4_evening.json", "Tri-State Lotto (NH/ME/VT) — Pick 4 Evening (1985-2026, 42 Years)", "nh/tri-state-pick-4-evening", 1985, 2026),

    # 11. NEW MEXICO (NM)
    ("w4_nm_roadrunner", "nm_roadrunner_cash.json", "New Mexico Lottery — Roadrunner Cash (1998-2026)", "nm/road-runner-cash", 1998, 2026),
    ("w4_nm_pick3_day", "nm_pick3_day.json", "New Mexico Lottery — Pick 3 Day (2014-2026)", "nm/pick-3-plus-day", 2014, 2026),
    ("w4_nm_pick3_eve", "nm_pick3_evening.json", "New Mexico Lottery — Pick 3 Evening (2000-2026)", "nm/pick-3-plus-evening", 2000, 2026),
    ("w4_nm_pick4_day", "nm_pick4_day.json", "New Mexico Lottery — Pick 4 Day (2019-2026)", "nm/pick-4-plus-day", 2019, 2026),
    ("w4_nm_pick4_eve", "nm_pick4_evening.json", "New Mexico Lottery — Pick 4 Evening (2019-2026)", "nm/pick-4-plus-evening", 2019, 2026),

    # 12. NORTH DAKOTA (ND — Plains 4-state 2by2 attributed cleanly ONCE to ND)
    ("w4_nd_2by2", "nd_2by2.json", "North Dakota Lottery / MUSL Plains (ND/KS/NE/WY) — 2by2 (2002-2026)", "nd/2by2", 2002, 2026),

    # 13. OKLAHOMA (OK)
    ("w4_ok_cash5", "ok_cash5.json", "Oklahoma Lottery — Cash 5 (2006-2026)", "ok/cash-5", 2006, 2026),
    ("w4_ok_pick3", "ok_pick3.json", "Oklahoma Lottery — Pick 3 (2005-2026)", "ok/pick-3", 2005, 2026),

    # 14. RHODE ISLAND (RI)
    ("w4_ri_wild_money", "ri_wild_money.json", "Rhode Island Lottery — Wild Money (2002-2026)", "ri/wild-money", 2002, 2026),
    ("w4_ri_numbers_eve", "ri_numbers_evening.json", "Rhode Island Lottery — The Numbers Evening (2001-2026)", "ri/numbers-game-evening", 2001, 2026),
    ("w4_ri_numbers_mid", "ri_numbers_midday.json", "Rhode Island Lottery — The Numbers Midday (2014-2026)", "ri/numbers-game-midday", 2014, 2026),

    # 15. SOUTH DAKOTA (SD)
    ("w4_sd_dakota_cash", "sd_dakota_cash.json", "South Dakota Lottery — Dakota Cash (1998-2026)", "sd/dakota-cash", 1998, 2026),

    # 16. TENNESSEE (TN)
    ("w4_tn_cash", "tn_tennessee_cash.json", "Tennessee Education Lottery — Tennessee Cash (2010-2026)", "tn/tennessee-cash", 2010, 2026),
    ("w4_tn_daily_jp", "tn_daily_tennessee_jackpot.json", "Tennessee Education Lottery — Daily Tennessee Jackpot (2023-2026)", "tn/daily-tennessee-jackpot", 2023, 2026),
    ("w4_tn_cash3_morn", "tn_cash3_morning.json", "Tennessee Education Lottery — Cash 3 Morning (2013-2026)", "tn/cash-3-morning", 2013, 2026),
    ("w4_tn_cash3_mid", "tn_cash3_midday.json", "Tennessee Education Lottery — Cash 3 Midday (2005-2026)", "tn/cash-3-midday", 2005, 2026),
    ("w4_tn_cash3_eve", "tn_cash3_evening.json", "Tennessee Education Lottery — Cash 3 Evening (2004-2026)", "tn/cash-3-evening", 2004, 2026),
    ("w4_tn_cash4_morn", "tn_cash4_morning.json", "Tennessee Education Lottery — Cash 4 Morning (2013-2026)", "tn/cash-4-morning", 2013, 2026),
    ("w4_tn_cash4_mid", "tn_cash4_midday.json", "Tennessee Education Lottery — Cash 4 Midday (2005-2026)", "tn/cash-4-midday", 2005, 2026),
    ("w4_tn_cash4_eve", "tn_cash4_evening.json", "Tennessee Education Lottery — Cash 4 Evening (2005-2026)", "tn/cash-4-evening", 2005, 2026),

    # 17. VERMONT (VT — Tri-State Gimme 5 attributed cleanly ONCE to VT)
    ("w4_vt_gimme5", "vt_tristate_gimme5.json", "Tri-State Lotto (VT/NH/ME) — Gimme 5 (2013-2026)", "vt/gimme-5", 2013, 2026),

    # 18. WEST VIRGINIA (WV)
    ("w4_wv_cash25", "wv_cash25.json", "West Virginia Lottery — Cash 25 (2001-2026)", "wv/cash-25", 2001, 2026),
    ("w4_wv_daily3", "wv_daily3.json", "West Virginia Lottery — Daily 3 (2001-2026)", "wv/daily-3", 2001, 2026),
    ("w4_wv_daily4", "wv_daily4.json", "West Virginia Lottery — Daily 4 (2001-2026)", "wv/daily-4", 2001, 2026),

    # 19. WYOMING (WY)
    ("w4_wy_cowboy_draw", "wy_cowboy_draw.json", "Wyoming Lottery (WyoLotto) — Cowboy Draw (2015-2026)", "wy/cowboy-draw", 2015, 2026),

    # ======================== MUSL NATIONAL MULTI-STATE ========================
    ("w4_us_lotto_america", "us_lotto_america.json", "MUSL — Lotto America (2017-2026)", "ks/lotto-america", 2017, 2026),
    ("w4_us_hot_lotto", "us_hot_lotto.json", "MUSL — Hot Lotto (2005-2017, Retired; Eddie Tipton Forensic Benchmark)", "ok/hot-lotto", 2005, 2017),

    # ======================== EXISTING US STATES: NEW HIGH-VOLUME GAMES ========================
    # MICHIGAN
    ("w4_mi_daily3_eve", "mi_daily3_evening.json", "Michigan Lottery — Daily 3 Evening (1984-2026, 43 Years)", "mi/daily-3-evening", 1984, 2026),
    ("w4_mi_daily3_mid", "mi_daily3_midday.json", "Michigan Lottery — Daily 3 Midday (1996-2026, 31 Years)", "mi/daily-3-midday", 1996, 2026),
    ("w4_mi_daily4_eve", "mi_daily4_evening.json", "Michigan Lottery — Daily 4 Evening (1984-2026, 43 Years)", "mi/daily-4-evening", 1984, 2026),
    ("w4_mi_daily4_mid", "mi_daily4_midday.json", "Michigan Lottery — Daily 4 Midday (1996-2026, 31 Years)", "mi/daily-4-midday", 1996, 2026),
    ("w4_mi_keno", "mi_keno.json", "Michigan Lottery — Keno 22/80 (2001-2026)", "mi/keno", 2001, 2026),

    # WASHINGTON
    ("w4_wa_daily_game", "wa_daily_game.json", "Washington's Lottery — Pick 3 / Daily Game (1984-2026, 43 Years)", "wa/daily-game", 1984, 2026),
    ("w4_wa_daily_keno", "wa_daily_keno.json", "Washington's Lottery — Daily Keno 20/80 (2001-2026)", "wa/daily-keno", 2001, 2026),
    ("w4_wa_cash_pop", "wa_cash_pop.json", "Washington's Lottery — Cash Pop (2024-2026)", "wa/cash-pop", 2024, 2026),

    # CONNECTICUT
    ("w4_ct_play3_day", "ct_play3_day.json", "Connecticut Lottery — Play3 Day (1998-2026)", "ct/play3-day", 1998, 2026),
    ("w4_ct_play3_ngt", "ct_play3_night.json", "Connecticut Lottery — Play3 Night (1998-2026)", "ct/play3-night", 1998, 2026),
    ("w4_ct_play4_day", "ct_play4_day.json", "Connecticut Lottery — Play4 Day (1998-2026)", "ct/play4-day", 1998, 2026),
    ("w4_ct_play4_ngt", "ct_play4_night.json", "Connecticut Lottery — Play4 Night (1998-2026)", "ct/play4-night", 1998, 2026),

    # DELAWARE
    ("w4_de_play3_day", "de_play3_day.json", "Delaware Lottery — Play 3 Day (1994-2026)", "de/play-3-day", 1994, 2026),
    ("w4_de_play3_ngt", "de_play3_night.json", "Delaware Lottery — Play 3 Night (1994-2026)", "de/play-3-night", 1994, 2026),
    ("w4_de_play4_day", "de_play4_day.json", "Delaware Lottery — Play 4 Day (1994-2026)", "de/play-4-day", 1994, 2026),
    ("w4_de_play4_ngt", "de_play4_night.json", "Delaware Lottery — Play 4 Night (1994-2026)", "de/play-4-night", 1994, 2026),
    ("w4_de_play5_ngt", "de_play5_night.json", "Delaware Lottery — Play 5 Night (2024-2026)", "de/play-5", 2024, 2026),

    # KENTUCKY
    ("w4_ky_pick3_eve", "ky_pick3_evening.json", "Kentucky Lottery — Pick 3 Evening (1998-2026)", "ky/pick-3-evening", 1998, 2026),
    ("w4_ky_pick3_mid", "ky_pick3_midday.json", "Kentucky Lottery — Pick 3 Midday (1999-2026)", "ky/pick-3-midday", 1999, 2026),
    ("w4_ky_pick4_eve", "ky_pick4_evening.json", "Kentucky Lottery — Pick 4 Evening (1998-2026)", "ky/pick-4-evening", 1998, 2026),
    ("w4_ky_pick4_mid", "ky_pick4_midday.json", "Kentucky Lottery — Pick 4 Midday (1999-2026)", "ky/pick-4-midday", 1999, 2026),

    # LOUISIANA
    ("w4_la_pick3", "la_pick3.json", "Louisiana Lottery — Pick 3 (1992-2026, 35 Years)", "la/pick-3", 1992, 2026),
    ("w4_la_pick4", "la_pick4.json", "Louisiana Lottery — Pick 4 (1999-2026)", "la/pick-4", 1999, 2026),
    ("w4_la_pick5", "la_pick5.json", "Louisiana Lottery — Pick 5 (2021-2026)", "la/pick-5", 2021, 2026),

    # MISSOURI
    ("w4_mo_pick3_eve", "mo_pick3_evening.json", "Missouri Lottery — Pick 3 Evening (1998-2026)", "mo/pick-3-evening", 1998, 2026),
    ("w4_mo_pick3_mid", "mo_pick3_midday.json", "Missouri Lottery — Pick 3 Midday (2004-2026)", "mo/pick-3-midday", 2004, 2026),
    ("w4_mo_pick4_eve", "mo_pick4_evening.json", "Missouri Lottery — Pick 4 Evening (1998-2026)", "mo/pick-4-evening", 1998, 2026),
    ("w4_mo_pick4_mid", "mo_pick4_midday.json", "Missouri Lottery — Pick 4 Midday (2004-2026)", "mo/pick-4-midday", 2004, 2026),

    # SOUTH CAROLINA
    ("w4_sc_pick3_eve", "sc_pick3_evening.json", "South Carolina Education Lottery — Pick 3 Evening (2002-2026)", "sc/pick-3-evening", 2002, 2026),
    ("w4_sc_pick3_mid", "sc_pick3_midday.json", "South Carolina Education Lottery — Pick 3 Midday (2003-2026)", "sc/pick-3-midday", 2003, 2026),
    ("w4_sc_pick4_eve", "sc_pick4_evening.json", "South Carolina Education Lottery — Pick 4 Evening (2003-2026)", "sc/pick-4-evening", 2003, 2026),
    ("w4_sc_pick4_mid", "sc_pick4_midday.json", "South Carolina Education Lottery — Pick 4 Midday (2003-2026)", "sc/pick-4-midday", 2003, 2026),

    # WISCONSIN
    ("w4_wi_pick3_eve", "wi_pick3_evening.json", "Wisconsin Lottery — Pick 3 Evening (1992-2026, 35 Years)", "wi/pick-3-evening", 1992, 2026),
    ("w4_wi_pick3_mid", "wi_pick3_midday.json", "Wisconsin Lottery — Pick 3 Midday (2020-2026)", "wi/pick-3-midday", 2020, 2026),
    ("w4_wi_pick4_eve", "wi_pick4_evening.json", "Wisconsin Lottery — Pick 4 Evening (1997-2026)", "wi/pick-4-evening", 1997, 2026),
    ("w4_wi_pick4_mid", "wi_pick4_midday.json", "Wisconsin Lottery — Pick 4 Midday (2020-2026)", "wi/pick-4-midday", 2020, 2026),

    # OREGON (4x daily Pick 4)
    ("w4_or_pick4_1pm", "or_pick4_1pm.json", "Oregon Lottery — Pick 4 1PM (2002-2026)", "or/pick-4-1pm", 2002, 2026),
    ("w4_or_pick4_4pm", "or_pick4_4pm.json", "Oregon Lottery — Pick 4 4PM (2002-2026)", "or/pick-4-4pm", 2002, 2026),
    ("w4_or_pick4_7pm", "or_pick4_7pm.json", "Oregon Lottery — Pick 4 7PM (2000-2026)", "or/pick-4-7pm", 2000, 2026),
    ("w4_or_pick4_10pm", "or_pick4_10pm.json", "Oregon Lottery — Pick 4 10PM (2002-2026)", "or/pick-4-10pm", 2002, 2026),

    # OHIO (Pick 5)
    ("w4_oh_pick5_eve", "oh_pick5_evening.json", "Ohio Lottery — Pick 5 Evening (2012-2026)", "oh/pick-5-evening", 2012, 2026),
    ("w4_oh_pick5_mid", "oh_pick5_midday.json", "Ohio Lottery — Pick 5 Midday (2012-2026)", "oh/pick-5-midday", 2012, 2026),

    # MARYLAND (Pick 5)
    ("w4_md_pick5_eve", "md_pick5_evening.json", "Maryland Lottery — Pick 5 Evening (2022-2026)", "md/pick-5-evening", 2022, 2026),
    ("w4_md_pick5_mid", "md_pick5_midday.json", "Maryland Lottery — Pick 5 Midday (2022-2026)", "md/pick-5-midday", 2022, 2026),

    # GEORGIA (Georgia Five)
    ("w4_ga_five_eve", "ga_five_evening.json", "Georgia Lottery — Georgia Five Evening (2010-2026)", "ga/georgia-five-evening", 2010, 2026),
    ("w4_ga_five_mid", "ga_five_midday.json", "Georgia Lottery — Georgia Five Midday (2010-2026)", "ga/georgia-five-midday", 2010, 2026),

    # ARIZONA (Pick 3 & Pick 4)
    ("w4_az_pick3_eve", "az_pick3_evening.json", "Arizona Lottery — Pick 3 Evening (1998-2026)", "az/pick-3-evening", 1998, 2026),
    ("w4_az_pick3_mid", "az_pick3_midday.json", "Arizona Lottery — Pick 3 Midday (2026)", "az/pick-3-midday", 2026, 2026),
    ("w4_az_pick4_eve", "az_pick4_evening.json", "Arizona Lottery — Pick 4 Evening (2026)", "az/pick-4-evening", 2026, 2026),
    ("w4_az_pick4_mid", "az_pick4_midday.json", "Arizona Lottery — Pick 4 Midday (2026)", "az/pick-4-midday", 2026, 2026),

    # COLORADO (Pick 3)
    ("w4_co_pick3_eve", "co_pick3_evening.json", "Colorado Lottery — Pick 3 Evening (2013-2026)", "co/pick-3", 2013, 2026),
    ("w4_co_pick3_mid", "co_pick3_midday.json", "Colorado Lottery — Pick 3 Midday (2016-2026)", "co/pick-3-midday", 2016, 2026),

    # INDIANA (Quick Draw 20/80 Keno)
    ("w4_in_qd_eve", "in_quick_draw_evening.json", "Hoosier Lottery (Indiana) — Quick Draw Evening (2009-2026)", "in/quick-draw-evening", 2009, 2026),
    ("w4_in_qd_mid", "in_quick_draw_midday.json", "Hoosier Lottery (Indiana) — Quick Draw Midday (2014-2026)", "in/quick-draw-midday", 2014, 2026),

    # FLORIDA (Cash Pop — 5x daily)
    ("w4_fl_cp_morn", "fl_cash_pop_morning.json", "Florida Lottery — Cash Pop Morning (2022-2026)", "fl/cash-pop-morning", 2022, 2026),
    ("w4_fl_cp_mat", "fl_cash_pop_matinee.json", "Florida Lottery — Cash Pop Matinee (2021-2026)", "fl/cash-pop-matinee", 2021, 2026),
    ("w4_fl_cp_aft", "fl_cash_pop_afternoon.json", "Florida Lottery — Cash Pop Afternoon (2021-2026)", "fl/cash-pop-afternoon", 2021, 2026),
    ("w4_fl_cp_eve", "fl_cash_pop_evening.json", "Florida Lottery — Cash Pop Evening (2021-2026)", "fl/cash-pop-evening", 2021, 2026),
    ("w4_fl_cp_ln", "fl_cash_pop_late_night.json", "Florida Lottery — Cash Pop Late Night (2021-2026)", "fl/cash-pop-late-night", 2021, 2026),

    # NORTH CAROLINA (Cash Pop — 5x daily)
    ("w4_nc_cp_mb", "nc_cash_pop_morning_buzz.json", "North Carolina Education Lottery — Cash Pop Morning Buzz (2024-2026)", "nc/cash-pop-morning-buzz", 2024, 2026),
    ("w4_nc_cp_lr", "nc_cash_pop_lunch_rush.json", "North Carolina Education Lottery — Cash Pop Lunch Rush (2024-2026)", "nc/cash-pop-lunch-rush", 2024, 2026),
    ("w4_nc_cp_co", "nc_cash_pop_clock_out.json", "North Carolina Education Lottery — Cash Pop Clock Out Cash (2024-2026)", "nc/cash-pop-clock-out-cash", 2024, 2026),
    ("w4_nc_cp_pp", "nc_cash_pop_primetime.json", "North Carolina Education Lottery — Cash Pop Primetime Pop (2024-2026)", "nc/cash-pop-primetime-pop", 2024, 2026),
    ("w4_nc_cp_mm", "nc_cash_pop_midnight.json", "North Carolina Education Lottery — Cash Pop Midnight Money (2024-2026)", "nc/cash-pop-midnight-money", 2024, 2026),
]


def main() -> None:
    t0 = time.time()
    pending = [
        sp for sp in LC_SPECS
        if not ((RAW_DIR / sp[1]).exists() and (RAW_DIR / sp[1]).stat().st_size > 400)
    ]
    print(
        f"Wave-4 US LC specs: {len(LC_SPECS)} total "
        f"({len(LC_SPECS) - len(pending)} cached, {len(pending)} pending)",
        flush=True,
    )

    with ThreadPoolExecutor(max_workers=6) as ex:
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
                    json.dumps(
                        {
                            "source_id": sid,
                            "url_template": f"https://www.lotterycorner.com/{slug}/{{year}}",
                            "draws": dedup,
                        },
                        ensure_ascii=False,
                    ),
                    encoding="utf-8",
                )
                b_cnt = sum(1 for r in dedup if r.get("bonus"))
                print(
                    f"  [{idx:3d}/{len(pending)}] {fname:32s} | {len(dedup):6d} draws "
                    f"(bonus={b_cnt:5d}) ({dedup[0]['draw_date']}..{dedup[-1]['draw_date']}) | {time.time()-t0:.0f}s",
                    flush=True,
                )
            else:
                print(f"  [EMPTY] {fname} ({slug})", flush=True)

    registry: list[dict[str, Any]] = []
    tot_draws = 0
    for sid, fname, title, slug, y0, y1 in LC_SPECS:
        out = RAW_DIR / fname
        if not (out.exists() and out.stat().st_size > 400):
            continue
        dedup = json.loads(out.read_text(encoding="utf-8")).get("draws", [])
        if not dedup:
            continue
        tot_draws += len(dedup)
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
            "notes": f"US state yearly draw archive ({first_d} to {last_d}, {len(dedup)} raw draws).",
        })

    registry.sort(key=lambda x: x["source_id"])
    reg_path = DATA_RAW / AGENT_SLUG / "_registry_us_w4.json"
    reg_path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    tot_mb = sum(x["file_bytes"] for x in registry) / (1024 * 1024)
    print(
        f"\nWAVE-4 US LC ARCHIVES COMPLETE: {len(registry)}/{len(LC_SPECS)} files, "
        f"{tot_draws:,} raw draws, {tot_mb:.2f} MB in {time.time()-t0:.1f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
