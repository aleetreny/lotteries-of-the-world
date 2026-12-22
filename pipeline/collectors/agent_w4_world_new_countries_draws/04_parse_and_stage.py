#!/usr/bin/env python3
"""Step 4: Parse all raw Wave-4 archives strictly from disk and stage normalized canonical tables.

Writes strictly inside data/staged/agent_w4_world_new_countries_draws/:
  - operators.csv (canonical operators ONLY for newly activated countries lacking one + lk_dlb)
  - games.csv (new games only; existing zero-draw flagships reuse their exact curated game_id)
  - game_rule_regimes.csv (regimes for all new games + missing NL/PT zero-draw flagship regimes)
  - draws.parquet
  - sources_manifest.csv (100% SHA-256 verified provenance for every raw file used)
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from pipeline.collectors.agent_w4_world_new_countries_draws.metadata_w4 import (
    EXISTING_ZERO_DRAW_MISSING_REGIMES,
    NEW_OPERATORS,
    make_game_and_regime,
)
from pipeline.schema import (
    DATA_CURATED,
    DATA_RAW,
    DATA_STAGED,
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_w4_world_new_countries_draws"
RAW_ROOT = DATA_RAW / AGENT_SLUG

# ---------------------------------------------------------------------------
# Helpers: Date & Number Parsing
# ---------------------------------------------------------------------------
NL_MONTHS = {
    "januari": 1, "februari": 2, "maart": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "augustus": 8, "september": 9, "oktober": 10, "november": 11, "december": 12,
}
FR_MONTHS = {
    "jan": 1, "janv": 1, "janvier": 1,
    "fév": 2, "fev": 2, "févr": 2, "fevr": 2, "février": 2, "fevrier": 2,
    "mar": 3, "mars": 3,
    "avr": 4, "avril": 4,
    "mai": 5,
    "juin": 6, "jun": 6,
    "juil": 7, "juillet": 7, "jul": 7,
    "aoû": 8, "aou": 8, "août": 8, "aout": 8,
    "sep": 9, "sept": 9, "septembre": 9,
    "oct": 10, "octobre": 10,
    "nov": 11, "novembre": 11,
    "déc": 12, "dec": 12, "décembre": 12, "decembre": 12,
}


def parse_lg_date(s: str) -> str | None:
    s = re.sub(r"\s+", " ", (s or "")).strip()
    for fmt in ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(s, fmt)
            if 1900 <= dt.year <= 2027:
                return dt.strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def parse_fr_date(s: str) -> str | None:
    s = re.sub(r"\s+", " ", (s or "")).strip().lower()
    m = re.search(r"(\d{1,2})\s+([a-zéû]+)\.?\s+(\d{4})", s)
    if not m:
        return None
    mon = FR_MONTHS.get(m.group(2).rstrip("."))
    if not mon:
        return None
    return f"{int(m.group(3)):04d}-{mon:02d}-{int(m.group(1)):02d}"


def parse_nl_date(text: str) -> str | None:
    s = (text or "").lower()
    # e.g. "10 december 2026", "31 december 2024", "1 juli 2016", "27 april 2025"
    m = re.search(r"(\d{1,2})[\s\-]+(" + "|".join(NL_MONTHS) + r")[\s\-]+(?:trekking[\s\-]+)?(20\d{2}|19\d{2})", s)
    if m:
        return f"{int(m.group(3)):04d}-{NL_MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    # Fallback: "Koningsdagtrekking 2024" -> April 27, "Oudejaarstrekking 2024" -> Dec 31
    m_yr = re.search(r"(20\d{2})", s)
    if m_yr:
        yr = int(m_yr.group(1))
        if "oudejaar" in s:
            return f"{yr:04d}-12-31"
        if "koningsdag" in s:
            return f"{yr:04d}-04-27"
        if "koninginnedag" in s:
            return f"{yr:04d}-04-30"
        m_mon = re.search(r"(" + "|".join(NL_MONTHS) + r")", s)
        m_day = re.search(r"\b(\d{1,2})\b", s)
        if m_mon and m_day and 1 <= int(m_day.group(1)) <= 31:
            return f"{yr:04d}-{NL_MONTHS[m_mon.group(1)]:02d}-{int(m_day.group(1)):02d}"
    return None


def parse_eu_amount(s: str) -> float | None:
    s = re.sub(r"[^\d,\.]", "", (s or "").strip())
    if not s:
        return None
    # European format: 1.712.565,00 or 600.000,00
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) == 2:
            s = "".join(parts[:-1]) + "." + parts[-1]
        else:
            s = s.replace(",", "")
    try:
        v = float(s)
        return v if v > 0 else None
    except ValueError:
        return None


def parse_simple_money(s: str) -> float | None:
    digits = re.sub(r"[^\d\.]", "", (s or "").replace(",", ""))
    if not digits:
        return None
    try:
        v = float(digits)
        return v if v > 0 else None
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Game Specifications for EVERY newly created LotteryGuru & Magayo game
# Format: key -> (game_id, operator_id, iso2, game_name, mechanic_family, ccy,
#                 k, n, main_min, main_max, m, b, same_pool, b_min, b_max, is_flagship, freq, context)
# ---------------------------------------------------------------------------
GAME_SPECS: dict[str, tuple[Any, ...]] = {
    # --- BELARUS (BY) ---
    "by_sportloto_6_49": ("by_sportloto_6_49", "by_sport_pari", "BY", "Belarus Sportloto 6/49", "matrix_draw", "BYN", 6, 49, 1, 49, 0, 0, False, None, None, True, "tri_weekly", "Flagship national 6/49 matrix lottery operated by Sport-Pari Belarus."),
    "by_sportloto_5_36": ("by_sportloto_5_36", "by_sport_pari", "BY", "Belarus Sportloto 5/36", "matrix_draw", "BYN", 5, 36, 1, 36, 1, 36, True, 1, 36, False, "daily", "Daily 5/36 + 1 bonus ball national lottery operated by Sport-Pari Belarus."),
    "by_keno": ("by_keno", "by_sport_pari", "BY", "Belarus Sport-Pari Keno (20/60)", "keno_style", "BYN", 20, 60, 1, 60, 0, 0, False, None, None, False, "daily", "Daily 20-from-60 Keno game operated by Sport-Pari Belarus."),

    # --- THIN-COUNTRY EUROPE/CAUCASUS DEEPENING (AZ, CY, MT, RS) ---
    "az_4_4": ("az_4_4", "az_azerlotereya", "AZ", "Azerbaijan Azerlotereya 4+4", "matrix_draw", "AZN", 4, 20, 1, 20, 4, 20, False, 1, 20, False, "daily", "Dual-drum 4/20 + 4/20 matrix draw operated by Azerlotereya OJSC."),
    "az_super_keno": ("az_super_keno", "az_azerlotereya", "AZ", "Azerbaijan Super Keno (20/70)", "keno_style", "AZN", 20, 70, 1, 70, 0, 0, False, None, None, False, "daily", "Daily 20/70 Keno lottery operated by Azerlotereya OJSC."),
    "cy_extra_5": ("cy_extra_5", "cy_opap_cyprus", "CY", "Cyprus OPAP Extra 5 (5/35)", "matrix_draw", "EUR", 5, 35, 1, 35, 0, 0, False, None, None, False, "twice_daily", "Twice-daily 5/35 matrix draw operated by OPAP Cyprus."),
    "mt_super_5_plus": ("mt_super_5_plus", "mt_national_lottery", "MT", "Malta Super 5 Plus (5/49)", "matrix_draw", "EUR", 5, 49, 1, 49, 0, 0, False, None, None, False, "weekly", "Weekly 5/49 draw operated by National Lottery plc (IZI Group) Malta."),
    "rs_loto_plus": ("rs_loto_plus", "rs_state_lottery_of_serbia", "RS", "Serbia Loto Plus (7/39)", "matrix_draw", "RSD", 7, 39, 1, 39, 0, 0, False, None, None, False, "bi_weekly", "Second-chance 7/39 draw operated by Drzavna Lutrija Srbije."),
    "rs_loto_5": ("rs_loto_5", "rs_state_lottery_of_serbia", "RS", "Serbia Loto 5 (5/35+1/10)", "matrix_draw", "RSD", 5, 35, 1, 35, 1, 10, False, 1, 10, False, "bi_weekly", "5/35 + 1/10 national lottery draw operated by Drzavna Lutrija Srbije."),

    # --- AFRICA (BJ, CM, UG, ZM, ZW) ---
    "bj_loto_5_90": ("bj_loto_5_90", "bj_lnb", "BJ", "Benin LNB Loto 5/90", "matrix_draw", "XOF", 5, 90, 1, 90, 0, 0, False, None, None, True, "multi_daily", "Flagship West African 5/90 lottery operated by Loterie Nationale du Benin (LNB)."),
    "cm_super_4_cagnotte": ("cm_super_4_cagnotte", "cm_pmuc", "CM", "Cameroon PMUC Super 4 Cagnotte (4/59)", "matrix_draw", "XAF", 4, 59, 1, 59, 0, 0, False, None, None, True, "daily", "National 4/59 draw game operated by Pari Mutuel Urbain Camerounais (PMUC)."),
    "ug_lotto": ("ug_lotto", "ug_national_lottery", "UG", "Uganda National Lottery Lotto (6/52+1)", "matrix_draw", "UGX", 6, 52, 1, 52, 1, 52, True, 1, 52, True, "bi_weekly", "Flagship 6/52 + 1 bonus national lottery operated under NLGRB / ITHUBA Uganda."),
    "ug_powerball": ("ug_powerball", "ug_national_lottery", "UG", "Uganda National Lottery PowerBall (5/50+1/20)", "matrix_draw", "UGX", 5, 50, 1, 50, 1, 20, False, 1, 20, False, "bi_weekly", "5/50 + 1/20 PowerBall game operated under Uganda National Lottery."),
    "zm_jackpot_6_38": ("zm_jackpot_6_38", "zm_state_lotteries", "ZM", "Zambia Lotto Jackpot 6/38", "matrix_draw", "ZMW", 6, 38, 1, 38, 1, 38, True, 1, 38, True, "weekly", "National 6/38 + 1 bonus jackpot lottery in Zambia."),
    "zm_mega_jackpot": ("zm_mega_jackpot", "zm_state_lotteries", "ZM", "Zambia Mega Jackpot (6/42+1)", "matrix_draw", "ZMW", 6, 42, 1, 42, 1, 42, True, 1, 42, False, "weekly", "Weekly 6/42 + 1 bonus jackpot game in Zambia."),
    "zm_6_of_90_daily": ("zm_6_of_90_daily", "zm_state_lotteries", "ZM", "Zambia 6/90 Daily Lotto", "matrix_draw", "ZMW", 6, 90, 1, 90, 1, 90, True, 1, 90, False, "daily", "Daily 6/90 + 1 bonus ball lottery in Zambia."),
    "zm_africa_millions": ("zm_africa_millions", "zm_state_lotteries", "ZM", "Zambia Africa Millions (6/90+1)", "matrix_draw", "ZMW", 6, 90, 1, 90, 1, 90, True, 1, 90, False, "weekly", "Weekly 6/90 + 1 bonus high-jackpot draw in Zambia."),
    "zm_zambia_millions": ("zm_zambia_millions", "zm_state_lotteries", "ZM", "Zambia Millions (6/49)", "matrix_draw", "ZMW", 6, 49, 1, 49, 0, 0, False, None, None, False, "daily", "6/49 matrix lottery draw in Zambia."),
    "zw_bonus_lotto": ("zw_bonus_lotto", "zw_state_lotteries", "ZW", "Zimbabwe Bonus Lotto (6/42+1)", "matrix_draw", "ZWG", 6, 42, 1, 42, 1, 42, True, 1, 42, True, "weekly", "6/42 + 1 bonus ball lottery operated in Zimbabwe."),
    "zw_pink_lotto": ("zw_pink_lotto", "zw_state_lotteries", "ZW", "Zimbabwe Pink Lotto (6/45+1)", "matrix_draw", "ZWG", 6, 45, 1, 45, 1, 45, True, 1, 45, False, "weekly", "6/45 + 1 bonus ball lottery operated in Zimbabwe."),

    # --- ASIA-PACIFIC & CAUCASUS (BT, GE, KH, LA, LK, MN, PG, UZ, WS) ---
    "bt_nightly_race": ("bt_nightly_race", "bt_bhutan_state_lotteries", "BT", "Bhutan Nightly Race (5/30)", "matrix_draw", "BTN", 5, 30, 1, 30, 0, 0, False, None, None, True, "daily", "Daily 5/30 draw operated under Bhutan State Lotteries."),
    "ge_lotto_6_42": ("ge_lotto_6_42", "ge_gnl", "GE", "Georgia National Lottery Lotto 6/42", "matrix_draw", "GEL", 6, 42, 1, 42, 1, 42, True, 1, 42, True, "bi_weekly", "Flagship 6/42 + 1 bonus national lottery operated by Georgian National Lottery."),
    "ge_golden_ball_5_35": ("ge_golden_ball_5_35", "ge_gnl", "GE", "Georgia Golden Ball 5/35", "matrix_draw", "GEL", 5, 35, 1, 35, 0, 0, False, None, None, False, "daily", "Daily 5/35 draw operated by Georgian National Lottery."),
    "kh_grand_dragon_4d": ("kh_grand_dragon_4d", "kh_cambodia_4d_operators", "KH", "Cambodia Grand Dragon Lotto 4D", "digits_draw", "KHR", 4, 10, 0, 9, 0, 0, False, None, None, True, "daily", "Daily 4-digit (0000-9999) licensed Cambodian 4D lottery."),
    "kh_good_4d": ("kh_good_4d", "kh_cambodia_4d_operators", "KH", "Cambodia Good 4D", "digits_draw", "KHR", 4, 10, 0, 9, 0, 0, False, None, None, False, "daily", "Daily 4-digit (0000-9999) licensed Cambodian 4D lottery."),
    "kh_perdana_4d": ("kh_perdana_4d", "kh_cambodia_4d_operators", "KH", "Cambodia Perdana 4D", "digits_draw", "KHR", 4, 10, 0, 9, 0, 0, False, None, None, False, "daily", "Daily 4-digit (0000-9999) licensed Cambodian 4D lottery."),
    "la_dev_lottery_5_45": ("la_dev_lottery_5_45", "la_lao_development_lottery", "LA", "Laos Development Lottery 5/45", "matrix_draw", "LAK", 5, 45, 1, 45, 0, 0, False, None, None, True, "tri_weekly", "State-owned 5/45 matrix lottery operated by Lao Development Lottery State Enterprise."),
    "lk_ada_kotipathi": ("lk_ada_kotipathi", "lk_dlb", "LK", "Sri Lanka DLB Ada Kotipathi (4/76)", "matrix_draw", "LKR", 4, 76, 1, 76, 0, 0, False, None, None, True, "daily", "Daily 4/76 + English letter flagship lottery operated by Development Lotteries Board (DLB) Sri Lanka."),
    "lk_development_fortune": ("lk_development_fortune", "lk_dlb", "LK", "Sri Lanka DLB Development Fortune (3/70+1/9)", "matrix_draw", "LKR", 3, 70, 1, 70, 1, 9, False, 1, 9, False, "daily", "3/70 + 1/9 bonus lottery operated by Development Lotteries Board (DLB) Sri Lanka."),
    "lk_jayoda": ("lk_jayoda", "lk_dlb", "LK", "Sri Lanka DLB Jayoda (4/68)", "matrix_draw", "LKR", 4, 68, 1, 68, 0, 0, False, None, None, False, "daily", "Daily 4/68 lottery operated by Development Lotteries Board (DLB) Sri Lanka."),
    "lk_super_ball": ("lk_super_ball", "lk_dlb", "LK", "Sri Lanka DLB Super Ball (4/80)", "matrix_draw", "LKR", 4, 80, 1, 80, 0, 0, False, None, None, False, "daily", "Daily 4/80 lottery operated by Development Lotteries Board (DLB) Sri Lanka."),
    "mn_lotto_6_42": ("mn_lotto_6_42", "mn_megaball", "MN", "Mongolia 6/42 Lotto", "matrix_draw", "MNT", 6, 42, 1, 42, 0, 0, False, None, None, True, "weekly", "National 6/42 matrix lottery operated in Mongolia."),
    "pg_paradise_jackpot": ("pg_paradise_jackpot", "pg_png_national_lottery", "PG", "Papua New Guinea Paradise Jackpot (6/30)", "matrix_draw", "PGK", 6, 30, 1, 30, 0, 0, False, None, None, True, "daily", "Daily 6/30 national jackpot lottery regulated by PNG National Gaming Control Board."),
    "pg_wantok_jackpot": ("pg_wantok_jackpot", "pg_png_national_lottery", "PG", "Papua New Guinea Wantok Jackpot (6/36+1)", "matrix_draw", "PGK", 6, 36, 1, 36, 1, 36, True, 1, 36, False, "weekly", "Weekly 6/36 + 1 bonus national lottery in Papua New Guinea."),
    "uz_omad_lotto": ("uz_omad_lotto", "uz_xalq_banki", "UZ", "Uzbekistan Omad Lotto (5/36)", "matrix_draw", "UZS", 5, 36, 1, 36, 0, 0, False, None, None, True, "weekly", "National 5/36 matrix lottery originally operated by Xalq Banki Uzbekistan."),
    "uz_sharqona_lotto": ("uz_sharqona_lotto", "uz_xalq_banki", "UZ", "Uzbekistan Sharqona Lotto (6/36+1)", "matrix_draw", "UZS", 6, 36, 1, 36, 1, 36, True, 1, 36, False, "weekly", "Weekly 6/36 + 1 bonus national lottery in Uzbekistan."),
    "uz_super_lotto": ("uz_super_lotto", "uz_xalq_banki", "UZ", "Uzbekistan Super Lotto (6/40+1)", "matrix_draw", "UZS", 6, 40, 1, 40, 1, 40, True, 1, 40, False, "weekly", "Weekly 6/40 + 1 bonus lottery in Uzbekistan."),
    "ws_samoa_national_lotto": ("ws_samoa_national_lotto", "ws_samoa_national_lottery", "WS", "Samoa National Lotto (6/35+1)", "matrix_draw", "WST", 6, 35, 1, 35, 1, 35, True, 1, 35, True, "weekly", "Flagship 6/35 + 1 bonus lottery licensed by Gambling Control Authority of Samoa."),

    # --- BOSNIA FEDERATION & EXTRA LATAM NATIONAL GAMES (BA, GT, PY, SR, SV) ---
    "ba_loto_6_39": ("ba_loto_6_39", "ba_lottery_of_bosnia_herzegovina", "BA", "Bosnia & Herzegovina Lutrija BiH Loto 6/39", "matrix_draw", "BAM", 6, 39, 1, 39, 1, 39, True, 1, 39, True, "bi_weekly", "Flagship 6/39 + 1 bonus draw operated by Lutrija Bosne i Hercegovine."),
    "gt_loto_quetzal": ("gt_loto_quetzal", "gt_loteria_santa_lucia", "GT", "Guatemala Loto Quetzal (6/38)", "matrix_draw", "GTQ", 6, 38, 1, 38, 0, 0, False, None, None, False, "bi_weekly", "6/38 electronic matrix lottery drawn in Guatemala."),
    "py_mega_pozo": ("py_mega_pozo", "py_conajzar", "PY", "Paraguay Mega Pozo (6/40)", "matrix_draw", "PYG", 6, 40, 1, 40, 0, 0, False, None, None, True, "bi_weekly", "6/40 national matrix lottery regulated by CONAJZAR Paraguay."),
    "py_mega_revancha": ("py_mega_revancha", "py_conajzar", "PY", "Paraguay Mega Revancha (6/40)", "matrix_draw", "PYG", 6, 40, 1, 40, 0, 0, False, None, None, False, "bi_weekly", "Second-chance 6/40 draw regulated by CONAJZAR Paraguay."),
    "py_mega_chance": ("py_mega_chance", "py_conajzar", "PY", "Paraguay Mega Chance (6/40)", "matrix_draw", "PYG", 6, 40, 1, 40, 0, 0, False, None, None, False, "bi_weekly", "Complementary 6/40 draw regulated by CONAJZAR Paraguay."),
    "sr_surinaamse_lotto": ("sr_surinaamse_lotto", "sr_surinaamse_lotto", "SR", "Suriname Surinaamse Lotto (6/32+1)", "matrix_draw", "SRD", 6, 32, 1, 32, 1, 32, True, 1, 32, True, "bi_weekly", "Flagship 6/32 + 1 bonus national lottery operated by Canadian Bank Note Suriname."),
    "sr_high_5": ("sr_high_5", "sr_surinaamse_lotto", "SR", "Suriname High 5 (5/26)", "matrix_draw", "SRD", 5, 26, 1, 26, 0, 0, False, None, None, False, "daily", "Daily 5/26 lottery operated by Surinaamse Lotto."),
    "sr_match_3": ("sr_match_3", "sr_surinaamse_lotto", "SR", "Suriname Match 3 (3/54)", "matrix_draw", "SRD", 3, 54, 1, 54, 0, 0, False, None, None, False, "daily", "Daily 3/54 draw operated by Surinaamse Lotto."),
    "sr_pay_day": ("sr_pay_day", "sr_surinaamse_lotto", "SR", "Suriname Pay Day (4/50)", "matrix_draw", "SRD", 4, 50, 1, 50, 0, 0, False, None, None, False, "bi_weekly", "Bi-weekly 4/50 draw operated by Surinaamse Lotto."),
    "sv_super_premio_loto": ("sv_super_premio_loto", "sv_lnb", "SV", "El Salvador Super Premio Loto (5/46)", "matrix_draw", "USD", 5, 46, 1, 46, 0, 0, False, None, None, False, "bi_weekly", "5/46 electronic lottery draw in El Salvador."),

    # --- CARIBBEAN & CENTRAL AMERICA (AG, AW, BB, BM, BS, BZ, CW, DM, GD, GY, HN, KN, LC, SX, VC, VI) ---
    "ag_super_lotto": ("ag_super_lotto", "ag_caribbean_lottery", "AG", "Antigua & Barbuda Super Lotto (5/35+1/10)", "matrix_draw", "XCD", 5, 35, 1, 35, 1, 10, False, 1, 10, True, "bi_weekly", "Multi-jurisdiction Caribbean Super Lotto (5/35 + 1/10 Super Ball) operated in Antigua & Barbuda."),
    "ag_lucky_pick": ("ag_lucky_pick", "ag_caribbean_lottery", "AG", "Antigua & Barbuda Lucky Pick (5/28)", "matrix_draw", "XCD", 5, 28, 1, 28, 0, 0, False, None, None, False, "daily", "Daily 5/28 Caribbean Lottery draw in Antigua & Barbuda."),
    "ag_pick_3": ("ag_pick_3", "ag_caribbean_lottery", "AG", "Antigua & Barbuda Pick 3", "digits_draw", "XCD", 3, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 3-digit (000-999) draw in Antigua & Barbuda."),
    "ag_pick_4": ("ag_pick_4", "ag_caribbean_lottery", "AG", "Antigua & Barbuda Pick 4", "digits_draw", "XCD", 4, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 4-digit (0000-9999) draw in Antigua & Barbuda."),

    "aw_lotto_5": ("aw_lotto_5", "aw_stichting_fundacion_lotto_pa_deporte", "AW", "Aruba Lotto 5 (5/35+1)", "matrix_draw", "AWG", 5, 35, 1, 35, 1, 35, True, 1, 35, True, "bi_weekly", "Flagship 5/35 + 1 bonus lottery operated by Fundacion Lotto pa Deporte Aruba."),
    "aw_mini_mega": ("aw_mini_mega", "aw_stichting_fundacion_lotto_pa_deporte", "AW", "Aruba Mini Mega (4/30+1/15)", "matrix_draw", "AWG", 4, 30, 1, 30, 1, 15, False, 1, 15, False, "bi_weekly", "4/30 + 1/15 Mega Ball lottery operated by Lotto di Aruba."),
    "aw_lotto_di_dia": ("aw_lotto_di_dia", "aw_stichting_fundacion_lotto_pa_deporte", "AW", "Aruba Lotto di Dia (5/30)", "matrix_draw", "AWG", 5, 30, 1, 30, 0, 0, False, None, None, False, "daily", "Daily 5/30 lottery operated by Lotto di Aruba."),

    "bb_super_lotto": ("bb_super_lotto", "bb_brightstar_antilles", "BB", "Barbados Super Lotto (5/35+1/10)", "matrix_draw", "BBD", 5, 35, 1, 35, 1, 10, False, 1, 10, True, "bi_weekly", "Multi-jurisdiction Caribbean Super Lotto operated in Barbados by Brightstar/IGT Antilles."),
    "bb_mega_6": ("bb_mega_6", "bb_brightstar_antilles", "BB", "Barbados Mega 6 (6/33)", "matrix_draw", "BBD", 6, 33, 1, 33, 0, 0, False, None, None, False, "tri_weekly", "National 6/33 lottery operated by The Barbados Lottery."),
    "bb_pick_3": ("bb_pick_3", "bb_brightstar_antilles", "BB", "Barbados Pick 3", "digits_draw", "BBD", 3, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Multi-daily 3-digit draw operated by The Barbados Lottery."),
    "bb_pick_4": ("bb_pick_4", "bb_brightstar_antilles", "BB", "Barbados Pick 4", "digits_draw", "BBD", 4, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Multi-daily 4-digit draw operated by The Barbados Lottery."),

    "bm_lucky_pick": ("bm_lucky_pick", "bm_caribbean_lottery", "BM", "Bermuda Lucky Pick (5/28)", "matrix_draw", "BMD", 5, 28, 1, 28, 0, 0, False, None, None, True, "daily", "Daily 5/28 Caribbean Lottery draw in Bermuda."),
    "bm_pay_day": ("bm_pay_day", "bm_caribbean_lottery", "BM", "Bermuda Pay Day (4/35+1/6)", "matrix_draw", "BMD", 4, 35, 1, 35, 1, 6, False, 1, 6, False, "daily", "Daily 4/35 + 1/6 Caribbean Lottery draw in Bermuda."),

    "bs_paradise_5": ("bs_paradise_5", "bs_bahamas_gaming_houses", "BS", "Bahamas Paradise 5 (5/36)", "matrix_draw", "BSD", 5, 36, 1, 36, 0, 0, False, None, None, True, "daily", "Daily 5/36 domestic lotto operated under Bahamas Gaming Board regulation."),

    "bz_fantasy_5": ("bz_fantasy_5", "bz_belize_government_lotteries", "BZ", "Belize Fantasy 5 (5/39)", "matrix_draw", "BZD", 5, 39, 1, 39, 0, 0, False, None, None, True, "tri_weekly", "Flagship 5/39 national draw lottery in Belize."),

    "cw_korsou": ("cw_korsou", "cw_fwnk", "CW", "Curacao Wega di Number Korsou (4D)", "digits_draw", "XCG", 4, 10, 0, 9, 0, 0, False, None, None, True, "daily", "Daily 4-digit (0000-9999) 1st Prize draw regulated by Fundashon Wega di Number Korsou (FWNK)."),

    "dm_super_6": ("dm_super_6", "dm_dominica_national_lottery", "DM", "Dominica Super 6 (6/28)", "matrix_draw", "XCD", 6, 28, 1, 28, 0, 0, False, None, None, True, "bi_weekly", "Windward Islands 6/28 flagship lottery operated by Dominica National Lottery."),
    "dm_powerball": ("dm_powerball", "dm_dominica_national_lottery", "DM", "Dominica Powerball (4/30+1/5)", "matrix_draw", "XCD", 4, 30, 1, 30, 1, 5, False, 1, 5, False, "bi_weekly", "4/30 + 1/5 Powerball draw operated by Dominica National Lottery."),
    "dm_play_4": ("dm_play_4", "dm_dominica_national_lottery", "DM", "Dominica Play 4 (4/22)", "matrix_draw", "XCD", 4, 22, 1, 22, 0, 0, False, None, None, False, "daily", "Daily 4/22 matrix draw operated by Dominica National Lottery."),

    "gd_lotto": ("gd_lotto", "gd_national_lotteries_authority_grenada", "GD", "Grenada NLA Lotto (5/34)", "matrix_draw", "XCD", 5, 34, 1, 34, 0, 0, False, None, None, True, "bi_weekly", "Flagship 5/34 + letter lottery operated by National Lotteries Authority of Grenada."),
    "gd_super_6": ("gd_super_6", "gd_national_lotteries_authority_grenada", "GD", "Grenada Super 6 (6/28)", "matrix_draw", "XCD", 6, 28, 1, 28, 0, 0, False, None, None, False, "bi_weekly", "Windward Islands 6/28 lottery in Grenada."),
    "gd_daily_pick_3": ("gd_daily_pick_3", "gd_national_lotteries_authority_grenada", "GD", "Grenada Daily Pick 3", "digits_draw", "XCD", 3, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 3-digit draw operated by Grenada NLA."),
    "gd_daily_cash_4": ("gd_daily_cash_4", "gd_national_lotteries_authority_grenada", "GD", "Grenada Daily Cash 4", "digits_draw", "XCD", 4, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 4-digit draw operated by Grenada NLA."),

    "gy_lotto_supa_6": ("gy_lotto_supa_6", "gy_guyana_lottery_company", "GY", "Guyana Lotto Supa 6 (6/28+1)", "matrix_draw", "GYD", 6, 28, 1, 28, 1, 28, True, 1, 28, True, "bi_weekly", "Flagship 6/28 + 1 free-letter/bonus lottery operated by Guyana Lottery Company."),
    "gy_daily_millions": ("gy_daily_millions", "gy_guyana_lottery_company", "GY", "Guyana Daily Millions (5/26)", "matrix_draw", "GYD", 5, 26, 1, 26, 0, 0, False, None, None, False, "daily", "Daily 5/26 lottery operated by Guyana Lottery Company."),
    "gy_pay_day": ("gy_pay_day", "gy_guyana_lottery_company", "GY", "Guyana Pay Day (5/17)", "matrix_draw", "GYD", 5, 17, 1, 17, 0, 0, False, None, None, False, "daily", "Daily 5/17 lottery operated by Guyana Lottery Company."),

    "hn_loto_super_premio": ("hn_loto_super_premio", "hn_loterias_electronicas_de_honduras_s_a", "HN", "Honduras LOTO Super Premio (6/33)", "matrix_draw", "HNL", 6, 33, 1, 33, 0, 0, False, None, None, True, "bi_weekly", "Flagship 6/33 electronic lottery operated by Loterias Electronicas de Honduras (LOTO)."),
    "hn_pega_3_2100": ("hn_pega_3_2100", "hn_loterias_electronicas_de_honduras_s_a", "HN", "Honduras LOTO Pega 3 (3/100)", "matrix_draw", "HNL", 3, 100, 0, 99, 0, 0, False, None, None, False, "daily", "Daily 9 PM draw of three 2-digit numbers (00-99) operated by LOTO Honduras."),

    "kn_super_lotto": ("kn_super_lotto", "kn_caribbean_lottery", "KN", "Saint Kitts & Nevis Super Lotto (5/35+1/10)", "matrix_draw", "XCD", 5, 35, 1, 35, 1, 10, False, 1, 10, True, "bi_weekly", "Multi-jurisdiction Caribbean Super Lotto operated in Saint Kitts & Nevis."),
    "kn_lucky_pick": ("kn_lucky_pick", "kn_caribbean_lottery", "KN", "Saint Kitts & Nevis Lucky Pick (5/28)", "matrix_draw", "XCD", 5, 28, 1, 28, 0, 0, False, None, None, False, "daily", "Daily 5/28 Caribbean Lottery draw in Saint Kitts & Nevis."),
    "kn_pay_day": ("kn_pay_day", "kn_caribbean_lottery", "KN", "Saint Kitts & Nevis Pay Day (4/35+1/6)", "matrix_draw", "XCD", 4, 35, 1, 35, 1, 6, False, 1, 6, False, "daily", "Daily 4/35 + 1/6 draw in Saint Kitts & Nevis."),

    "lc_super_6": ("lc_super_6", "lc_st_lucia_national_lottery", "LC", "Saint Lucia Super 6 (6/28)", "matrix_draw", "XCD", 6, 28, 1, 28, 0, 0, False, None, None, True, "bi_weekly", "Windward Islands 6/28 flagship lottery operated by Saint Lucia National Lottery."),
    "lc_double_daily_grand": ("lc_double_daily_grand", "lc_st_lucia_national_lottery", "LC", "Saint Lucia Double Daily Grand (4/22)", "matrix_draw", "XCD", 4, 22, 1, 22, 0, 0, False, None, None, False, "daily", "Daily 4/22 lottery operated by Saint Lucia National Lottery."),
    "lc_power_play": ("lc_power_play", "lc_st_lucia_national_lottery", "LC", "Saint Lucia Power Play (4/30+1/5)", "matrix_draw", "XCD", 4, 30, 1, 30, 1, 5, False, 1, 5, False, "bi_weekly", "4/30 + 1/5 draw operated by Saint Lucia National Lottery."),

    "sx_super_lotto": ("sx_super_lotto", "sx_caribbean_lottery", "SX", "Sint Maarten Super Lotto (5/35+1/10)", "matrix_draw", "XCG", 5, 35, 1, 35, 1, 10, False, 1, 10, True, "bi_weekly", "Multi-jurisdiction Caribbean Super Lotto operated in Sint Maarten."),
    "sx_lucky_pick": ("sx_lucky_pick", "sx_caribbean_lottery", "SX", "Sint Maarten Lucky Pick (5/28)", "matrix_draw", "XCG", 5, 28, 1, 28, 0, 0, False, None, None, False, "daily", "Daily 5/28 Caribbean Lottery draw in Sint Maarten."),
    "sx_pick_3": ("sx_pick_3", "sx_caribbean_lottery", "SX", "Sint Maarten Pick 3", "digits_draw", "XCG", 3, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 3-digit draw in Sint Maarten."),
    "sx_pick_4": ("sx_pick_4", "sx_caribbean_lottery", "SX", "Sint Maarten Pick 4", "digits_draw", "XCG", 4, 10, 0, 9, 0, 0, False, None, None, False, "multi_daily", "Daily 4-digit draw in Sint Maarten."),

    "vc_super_6": ("vc_super_6", "vc_nla_svg", "VC", "Saint Vincent & Grenadines Super 6 (6/28)", "matrix_draw", "XCD", 6, 28, 1, 28, 0, 0, False, None, None, True, "bi_weekly", "Windward Islands 6/28 flagship lottery operated by SVG National Lotteries Authority."),
    "vc_lotto": ("vc_lotto", "vc_nla_svg", "VC", "Saint Vincent & Grenadines Lotto (5/36+1)", "matrix_draw", "XCD", 5, 36, 1, 36, 1, 36, True, 1, 36, False, "bi_weekly", "5/36 + 1 bonus lottery operated by SVG National Lotteries Authority."),

    "vi_super_lotto": ("vi_super_lotto", "vi_caribbean_lottery", "VI", "US Virgin Islands Super Lotto (5/35+1/10)", "matrix_draw", "USD", 5, 35, 1, 35, 1, 10, False, 1, 10, True, "bi_weekly", "Multi-jurisdiction Caribbean Super Lotto operated in the US Virgin Islands."),
    "vi_lucky_pick": ("vi_lucky_pick", "vi_caribbean_lottery", "VI", "US Virgin Islands Lucky Pick (5/28)", "matrix_draw", "USD", 5, 28, 1, 28, 0, 0, False, None, None, False, "daily", "Daily 5/28 Caribbean Lottery draw in the US Virgin Islands."),
    "vi_pay_day": ("vi_pay_day", "vi_caribbean_lottery", "VI", "US Virgin Islands Pay Day (4/35+1/6)", "matrix_draw", "USD", 4, 35, 1, 35, 1, 6, False, 1, 6, False, "daily", "Daily 4/35 + 1/6 Caribbean Lottery draw in the US Virgin Islands."),
}

# Excluded keys due to audited upstream mirror anomaly
EXCLUDED_LG_KEYS = {"cy_joker"}


def main() -> None:
    curated_games = set(pd.read_csv(DATA_CURATED / "games.csv", dtype=str)["game_id"])
    curated_ops = set(pd.read_csv(DATA_CURATED / "operators.csv", dtype=str)["operator_id"])
    curated_iso = set(pd.read_csv(DATA_CURATED / "countries.csv", dtype=str)["iso2"])

    all_draws: list[dict[str, Any]] = []
    new_games: dict[str, dict[str, Any]] = {}
    new_regimes: dict[str, dict[str, Any]] = {r["regime_id"]: r for r in EXISTING_ZERO_DRAW_MISSING_REGIMES}
    manifest_rows: list[dict[str, Any]] = []

    def register_new_game(game_row: dict[str, Any], regime_row: dict[str, Any]) -> None:
        gid = game_row["game_id"]
        if gid not in curated_games:
            new_games[gid] = game_row
        new_regimes[regime_row["regime_id"]] = regime_row

    # -----------------------------------------------------------------------
    # A. OFFICIAL WORLD (JO, MK, BA, TG, SN, NL, PT, VN)
    # -----------------------------------------------------------------------
    ow_dir = RAW_ROOT / "official_world"
    ow_meta_path = ow_dir / "_meta_official_world.json"
    ow_meta_by_file: dict[str, dict[str, Any]] = {}
    if ow_meta_path.exists():
        for m in json.loads(ow_meta_path.read_text(encoding="utf-8")):
            ow_meta_by_file[Path(m["local_path"]).name] = m

    # 1. JO jo_charity_lotto (existing zero-draw flagship!)
    p_jo = ow_dir / "jo_charity_lotto.json.gz"
    if p_jo.exists():
        d = json.loads(gzip.open(p_jo, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_jo_charity_lotto"
        cnt = 0
        for row in d.get("draws", []):
            # Parse date from header or label: "Draw#341-20 December 2026"
            txt = row.get("header") or row.get("label") or ""
            m_no = re.search(r"#\s*(\d+)", txt)
            m_dt = re.search(r"(\d{1,2}\s+[A-Za-z]+\s+20\d{2})", txt)
            dt_iso = parse_lg_date(m_dt.group(1)) if m_dt else None
            balls = [int(x) for x in row.get("balls", []) if 1 <= int(x) <= 32]
            if dt_iso and len(balls) == 6 and len(set(balls)) == 6:
                dno = m_no.group(1) if m_no else str(row.get("option_id", ""))
                all_draws.append({
                    "draw_id": make_draw_id("jo_charity_lotto", dt_iso, dno or 1),
                    "game_id": "jo_charity_lotto",
                    "iso2": "JO",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": json_int_list(balls, sort=True),
                    "main_numbers_drawn_order": json_int_list(balls, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": None,  # Banner shows upcoming jackpot, not per-draw historical jackpot
                    "jackpot_currency": "JOD",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Jordan Charity Lotto (GUVS) Complete Official Draw Archive 2023-2026 (lottojordan.com)",
            "https://lottojordan.com/en/results", p_jo,
            "Official Public Draw Results (Facts) via Jordan Charity Lottery (GUVS)",
            "public_facts_only", cnt, "Complete 6/32 official archive (Draw #1 to #341).",
        ))

    # 2. MK North Macedonia: Loto 7/37 + Joker 6-digit
    p_mk = ow_dir / "mk_loto_7_37.json.gz"
    if p_mk.exists():
        d = json.loads(gzip.open(p_mk, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_mk_loto_7_37"
        g7, r7 = make_game_and_regime(
            "mk_loto_7_37", "mk_national_lottery", "MK", "North Macedonia Loto 7/37",
            "matrix_draw", "MKD", 7, 37, 1, 37, is_flagship=True, draw_freq="bi_weekly",
            launch_year=2019, effective_from="2019-01-01",
            context="Flagship 7/37 national lottery operated by Drzavna Lotarija na Severna Makedonija.",
            source_url="https://loto.mk/Results",
        )
        gj, rj = make_game_and_regime(
            "mk_joker", "mk_national_lottery", "MK", "North Macedonia Joker (6-Digit)",
            "digits_draw", "MKD", 6, 10, 0, 9, is_flagship=False, draw_freq="bi_weekly",
            launch_year=2019, effective_from="2019-01-01",
            context="6-digit Joker add-on draw conducted alongside North Macedonia Loto 7/37.",
            source_url="https://loto.mk/Results",
        )
        register_new_game(g7, r7)
        register_new_game(gj, rj)
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            balls = [int(x) for x in row.get("main_balls", []) if 1 <= int(x) <= 37]
            dno = f"{row.get('draw_no','')}/{row.get('year','')}"
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and len(balls) == 7 and len(set(balls)) == 7:
                all_draws.append({
                    "draw_id": make_draw_id("mk_loto_7_37", dt_iso, row.get("draw_no", 1)),
                    "game_id": "mk_loto_7_37",
                    "iso2": "MK",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": json_int_list(balls, sort=True),
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": parse_eu_amount(row.get("jackpot_str", "")),
                    "jackpot_currency": "MKD",
                    "jackpot_winners": row.get("jackpot_winners"),
                    "total_prize_pool_local": parse_eu_amount(row.get("prize_pool_str", "")),
                    "source_id": sid,
                })
                cnt += 1
                jok = [int(x) for x in row.get("joker_digits", []) if 0 <= int(x) <= 9]
                if len(jok) == 6:
                    all_draws.append({
                        "draw_id": make_draw_id("mk_joker", dt_iso, row.get("draw_no", 1)),
                        "game_id": "mk_joker",
                        "iso2": "MK",
                        "draw_date": dt_iso,
                        "draw_year": int(dt_iso[:4]),
                        "draw_number": dno,
                        "main_numbers": json_int_list(jok, sort=True),
                        "main_numbers_drawn_order": json_int_list(jok, sort=False),
                        "bonus_numbers": "",
                        "ticket_number_str": "".join(str(x) for x in jok),
                        "extra_label": "",
                        "jackpot_local": None,
                        "jackpot_currency": "MKD",
                        "jackpot_winners": None,
                        "total_prize_pool_local": None,
                        "source_id": sid,
                    })
                    cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "North Macedonia Drzavna Lotarija Loto 7/37 & Joker Official Archive 2019-2026 (loto.mk)",
            "https://loto.mk/Results", p_mk,
            "Official Public Draw Results (Facts) via National Lottery of North Macedonia (loto.mk)",
            "public_facts_only", cnt, "Complete official Loto 7/37 and Joker 6-digit reports 2019-2026.",
        ))

    # 3. BA Bosnia & Herzegovina: Lutrija Republike Srpske (Loto 7/39 & Loto 5)
    p_ba = ow_dir / "ba_lutrijars_loto.json.gz"
    if p_ba.exists():
        d = json.loads(gzip.open(p_ba, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_ba_lutrijars_loto"
        gb7, rb7 = make_game_and_regime(
            "ba_loto_7_39", "ba_lottery_of_the_republic_of_srpska", "BA", "Bosnia & Herzegovina Lutrija RS Loto 7/39",
            "matrix_draw", "BAM", 7, 39, 1, 39, is_flagship=False, draw_freq="bi_weekly",
            effective_from="2005-01-01",
            context="Joint cross-border 7/39 draw operated in Republika Srpska (Bosnia & Herzegovina) by Lutrija Republike Srpske.",
            source_url="https://lutrijars.com/category/loto/",
        )
        gb5, rb5 = make_game_and_regime(
            "ba_loto_5", "ba_lottery_of_the_republic_of_srpska", "BA", "Bosnia & Herzegovina Lutrija RS Loto 5 (5/35+1/10)",
            "matrix_draw", "BAM", 5, 35, 1, 35, 1, 10, False, 1, 10, is_flagship=False, draw_freq="bi_weekly",
            effective_from="2020-01-01",
            context="5/35 + 1/10 draw officially reported in BAM by Lutrija Republike Srpske.",
            source_url="https://lutrijars.com/category/loto5/",
        )
        register_new_game(gb7, rb7)
        register_new_game(gb5, rb5)
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso):
                continue
            dno = str(row.get("draw_number") or "")
            if row.get("kind") == "loto7":
                balls = [int(x) for x in row.get("main_balls", []) if 1 <= int(x) <= 39]
                if len(balls) == 7 and len(set(balls)) == 7:
                    all_draws.append({
                        "draw_id": make_draw_id("ba_loto_7_39", dt_iso, dno or 1),
                        "game_id": "ba_loto_7_39",
                        "iso2": "BA",
                        "draw_date": dt_iso,
                        "draw_year": int(dt_iso[:4]),
                        "draw_number": dno,
                        "main_numbers": json_int_list(balls, sort=True),
                        "main_numbers_drawn_order": "",
                        "bonus_numbers": "",
                        "ticket_number_str": "",
                        "extra_label": "",
                        "jackpot_local": None,
                        "jackpot_currency": "BAM",
                        "jackpot_winners": None,
                        "total_prize_pool_local": None,
                        "source_id": sid,
                    })
                    cnt += 1
            elif row.get("kind") == "loto5":
                balls = [int(x) for x in row.get("main_balls", []) if 1 <= int(x) <= 35]
                bon = [int(x) for x in row.get("bonus_balls", []) if 1 <= int(x) <= 10]
                if len(balls) == 5 and len(set(balls)) == 5:
                    all_draws.append({
                        "draw_id": make_draw_id("ba_loto_5", dt_iso, dno or 1),
                        "game_id": "ba_loto_5",
                        "iso2": "BA",
                        "draw_date": dt_iso,
                        "draw_year": int(dt_iso[:4]),
                        "draw_number": dno,
                        "main_numbers": json_int_list(balls, sort=True),
                        "main_numbers_drawn_order": "",
                        "bonus_numbers": json_int_list(bon, sort=True) if bon else "",
                        "ticket_number_str": "",
                        "extra_label": "",
                        "jackpot_local": None,
                        "jackpot_currency": "BAM",
                        "jackpot_winners": None,
                        "total_prize_pool_local": None,
                        "source_id": sid,
                    })
                    cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Bosnia & Herzegovina Lutrija Republike Srpske Official Loto 7/39 & Loto 5 PDF Reports (lutrijars.com)",
            "https://lutrijars.com/category/loto/", p_ba,
            "Official Public Draw Reports (Facts) via Lutrija Republike Srpske",
            "public_facts_only", cnt, "Parsed official Lutrija RS Loto 7/39 and Loto 5 PDF draw reports.",
        ))

    # 4. TG Togo: LONATO Loto 5/90
    p_tg = ow_dir / "tg_lonato_loto_5_90.json.gz"
    if p_tg.exists():
        d = json.loads(gzip.open(p_tg, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_tg_lonato_5_90"
        gtg, rtg = make_game_and_regime(
            "tg_lonato_loto_5_90", "tg_lonato", "TG", "Togo LONATO Loto 5/90",
            "matrix_draw", "XOF", 5, 90, 1, 90, is_flagship=True, draw_freq="multi_daily",
            launch_year=1966, effective_from="1966-01-01",
            context="Flagship West African 5/90 lottery operated by Loterie Nationale Togolaise (LONATO) across Kadoo, Benz, Matinal, Diamant, and daily draws.",
            source_url="https://lonato.tg/resultats-des-tirages/",
        )
        register_new_game(gtg, rtg)
        cnt = 0
        seq_ctr: dict[str, int] = defaultdict(int)
        for row in d.get("rows", []):
            if len(row) < 9:
                continue
            label = str(row[5] or "").strip()
            dno = str(row[6] or "").strip()
            dt_raw = str(row[7] or "").strip()
            nums_raw = str(row[8] or "").strip()
            dt_iso = parse_lg_date(dt_raw)
            balls = [int(x) for x in re.findall(r"\b\d{1,2}\b", nums_raw) if 1 <= int(x) <= 90]
            if dt_iso and len(balls) == 5 and len(set(balls)) == 5:
                seq_ctr[dt_iso] += 1
                seq_id = f"{label.lower()}_{dno}" if (label and dno) else str(seq_ctr[dt_iso])
                seq_id = re.sub(r"[^a-z0-9_]", "", seq_id) or str(seq_ctr[dt_iso])
                all_draws.append({
                    "draw_id": make_draw_id("tg_lonato_loto_5_90", dt_iso, seq_id),
                    "game_id": "tg_lonato_loto_5_90",
                    "iso2": "TG",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": json_int_list(balls, sort=True),
                    "main_numbers_drawn_order": json_int_list(balls, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": json.dumps({"draw_name": label}, ensure_ascii=False) if label else "",
                    "jackpot_local": None,
                    "jackpot_currency": "XOF",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Togo LONATO Official Loto 5/90 Draw Archive (lonato.tg)",
            "https://lonato.tg/resultats-des-tirages/", p_tg,
            "Official Public Draw Results (Facts) via Loterie Nationale Togolaise (LONATO)",
            "public_facts_only", cnt, "Complete official LONATO wpDataTables 5/90 draw records.",
        ))

    # 5. SN Senegal: LONASE Senloto Jackpot (4/56)
    p_sn = ow_dir / "sn_lonase_senloto.json.gz"
    if p_sn.exists():
        d = json.loads(gzip.open(p_sn, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_sn_lonase_senloto"
        gsn, rsn = make_game_and_regime(
            "sn_lonase_senloto_jackpot", "sn_lonase", "SN", "Senegal LONASE Senloto Jackpot (4/56)",
            "matrix_draw", "XOF", 4, 56, 1, 56, is_flagship=True, draw_freq="tri_weekly",
            launch_year=2024, effective_from="2020-01-01",
            context="Official 4-from-56 jackpot lottery operated by Loterie Nationale Senegalaise (LONASE).",
            source_url="https://www.lonase.sn/resultats-senloto-jackpot/",
        )
        register_new_game(gsn, rsn)
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = parse_fr_date(row.get("date_text", ""))
            balls = [int(x) for x in row.get("balls", []) if 1 <= int(x) <= 56]
            if dt_iso and len(balls) == 4 and len(set(balls)) == 4:
                jp_txt = re.sub(r"[^\d]", "", row.get("jackpot_text", ""))
                jp_val = float(jp_txt) if jp_txt and float(jp_txt) > 0 else None
                all_draws.append({
                    "draw_id": make_draw_id("sn_lonase_senloto_jackpot", dt_iso, 1),
                    "game_id": "sn_lonase_senloto_jackpot",
                    "iso2": "SN",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(balls, sort=True),
                    "main_numbers_drawn_order": json_int_list(balls, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": "",
                    "jackpot_local": jp_val,
                    "jackpot_currency": "XOF",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Senegal LONASE Official Senloto Jackpot (4/56) Archive (lonase.sn)",
            "https://www.lonase.sn/resultats-senloto-jackpot/", p_sn,
            "Official Public Draw Results (Facts) via Loterie Nationale Senegalaise (LONASE)",
            "public_facts_only", cnt, "Official LONASE Senloto Jackpot draws with XOF jackpots.",
        ))

    # 6. NL nl_staatsloterij (existing zero-draw flagship!)
    p_nl = ow_dir / "nl_staatsloterij.json.gz"
    if p_nl.exists():
        d = json.loads(gzip.open(p_nl, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_nl_staatsloterij"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = parse_nl_date(row.get("title", "") + " " + row.get("path", ""))
            tix = (row.get("top_ticket") or "").strip()
            if dt_iso and re.match(r"^[A-Z]{2}\s+\d{5}$", tix):
                jp = row.get("top_prize_eur")
                jp = float(jp) if jp and float(jp) > 0 else None
                all_draws.append({
                    "draw_id": make_draw_id("nl_staatsloterij", dt_iso, 1),
                    "game_id": "nl_staatsloterij",
                    "iso2": "NL",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": "",
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": json.dumps({"draw_title": row.get("title", ""), "prize_tier": row.get("top_label", "")}, ensure_ascii=False),
                    "jackpot_local": jp,
                    "jackpot_currency": "EUR",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Netherlands Staatsloterij Historical Winning Tickets 2008-2026 (staatsloterijuitslag.nl)",
            "https://www.staatsloterijuitslag.nl/vorige-trekkingen/", p_nl,
            "Official Public Draw Results (Facts) via staatsloterijuitslag.nl",
            "public_facts_only", cnt, "Monthly, Koningsdag, and Oudejaarstrekking top-prize full ticket numbers.",
        ))

    # 7. PT pt_lotaria_classica (existing zero-draw flagship!)
    p_pt = ow_dir / "pt_lotaria_classica.json.gz"
    if p_pt.exists():
        d = json.loads(gzip.open(p_pt, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_pt_lotaria_classica"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_number") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix):
                ext = (row.get("extraction") or "").strip()
                jp = parse_eu_amount(row.get("prize_eur_str", ""))
                all_draws.append({
                    "draw_id": make_draw_id("pt_lotaria_classica", dt_iso, ext.replace("/", "_") or 1),
                    "game_id": "pt_lotaria_classica",
                    "iso2": "PT",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": ext,
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": "",
                    "jackpot_local": jp,
                    "jackpot_currency": "EUR",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Portugal Jogos Santa Casa Lotaria Classica Official Archive (jogossantacasa.pt)",
            "https://www.jogossantacasa.pt/web/SCCartazResult/lotClass", p_pt,
            "Official Public Draw Results (Facts) via Santa Casa da Misericordia de Lisboa",
            "public_facts_only", cnt, "Official SCML Lotaria Classica 1o Premio 5-digit winning tickets.",
        ))

    # 8. VN vn_xo_so_kien_thiet (existing zero-draw flagship! Southern 6-digit TP.HCM)
    p_vn = ow_dir / "vn_xo_so_kien_thiet_hcm.json.gz"
    if p_vn.exists():
        d = json.loads(gzip.open(p_vn, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_vn_xskt_hcm"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            t6 = (row.get("ticket_6d") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{6}$", t6):
                digs = [int(ch) for ch in t6]
                all_draws.append({
                    "draw_id": make_draw_id("vn_xo_so_kien_thiet", dt_iso, "hcm"),
                    "game_id": "vn_xo_so_kien_thiet",
                    "iso2": "VN",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(digs, sort=True),
                    "main_numbers_drawn_order": json_int_list(digs, sort=False),
                    "bonus_numbers": "",
                    "ticket_number_str": t6,
                    "extra_label": json.dumps({"province": "Ho Chi Minh City (TP.HCM)", "region": "Southern", "prize_tier": "Giai Dac Biet"}, ensure_ascii=False),
                    "jackpot_local": None,
                    "jackpot_currency": "VND",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Vietnam Xo So Kien Thiet Ho Chi Minh City (6-Digit Southern) 2019-2026 (minhngoc.net.vn)",
            "https://www.minhngoc.net.vn/ket-qua-xo-so/mien-nam/tp-hcm.html", p_vn,
            "Official Public Draw Results (Facts) via minhngoc.net.vn archive",
            "public_facts_only", cnt, "Official Southern 6-digit Special Prize draws for TP.HCM provincial lottery.",
        ))

    # -----------------------------------------------------------------------
    # B. OFFICIAL LATAM ZERO-DRAW ICONS (MX, GT, SV, NI)
    # -----------------------------------------------------------------------
    lat_dir = RAW_ROOT / "official_latam"

    # 1. MX mx_sorteo_gordo_navidad
    p_mx = lat_dir / "mx_sorteo_gordo_navidad.json.gz"
    if p_mx.exists():
        d = json.loads(gzip.open(p_mx, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_mx_gordo_navidad"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_number") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix):
                dno = str(row.get("draw_number") or "")
                all_draws.append({
                    "draw_id": make_draw_id("mx_sorteo_gordo_navidad", dt_iso, dno or 1),
                    "game_id": "mx_sorteo_gordo_navidad",
                    "iso2": "MX",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": json.dumps({"series_prize_mxn": row.get("series_prize_mxn"), "series_count": 4}, ensure_ascii=False),
                    "jackpot_local": row.get("full_4series_mxn"),
                    "jackpot_currency": "MXN",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Mexico LOTENAL Official Sorteo Gordo de Navidad PDFs 2016-2025 (loterianacional.gob.mx)",
            "https://www.loterianacional.gob.mx/Mascarillas/ListasPremios", p_mx,
            "Official Public Draw Results (Facts) via Loteria Nacional de Mexico (LOTENAL)",
            "public_facts_only", cnt, "Official annual December Sorteo Gordo de Navidad PDF prize lists (#215-#224).",
        ))

    # 2. GT gt_loteria_santa_lucia
    p_gt = lat_dir / "gt_loteria_santa_lucia.json.gz"
    if p_gt.exists():
        d = json.loads(gzip.open(p_gt, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_gt_santa_lucia"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_1st") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix):
                dno = str(row.get("draw_number") or "")
                all_draws.append({
                    "draw_id": make_draw_id("gt_loteria_santa_lucia", dt_iso, dno or 1),
                    "game_id": "gt_loteria_santa_lucia",
                    "iso2": "GT",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": json.dumps({
                        "sorteo_type": row.get("kind", ""),
                        "segundo_premio": row.get("ticket_2nd", ""),
                        "tercer_premio": row.get("ticket_3rd", ""),
                    }, ensure_ascii=False),
                    "jackpot_local": row.get("prize_1st_gtq"),
                    "jackpot_currency": "GTQ",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Guatemala Loteria Santa Lucia Official Draw Results (prociegosysordos.org.gt)",
            "https://prociegosysordos.org.gt/resultados/", p_gt,
            "Official Public Draw Results (Facts) via Benemerito Comite Pro Ciegos y Sordos de Guatemala",
            "public_facts_only", cnt, "Official Ordinario and Extraordinario 5-digit Primer Premio draws.",
        ))

    # 3. SV sv_lotra
    p_sv = lat_dir / "sv_lotra.json.gz"
    if p_sv.exists():
        d = json.loads(gzip.open(p_sv, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_sv_lotra"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_number") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix) and int(tix) <= 39999:
                dno = str(row.get("draw_number") or "")
                all_draws.append({
                    "draw_id": make_draw_id("sv_lotra", dt_iso, dno or 1),
                    "game_id": "sv_lotra",
                    "iso2": "SV",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": "",
                    "jackpot_local": row.get("prize_usd"),
                    "jackpot_currency": "USD",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "El Salvador LNB Official LOTRA Prize List PDFs (lnb.gob.sv)",
            "https://www.lnb.gob.sv/servicios/lista-de-premios/", p_sv,
            "Official Public Draw Results (Facts) via Loteria Nacional de Beneficencia de El Salvador",
            "public_facts_only", cnt, "Official LOTRA 5-digit 1er Premio winning tickets cross-validated via 4-digit terminaciones.",
        ))

    # 4. NI ni_loteria_nacional
    p_ni = lat_dir / "ni_loteria_nacional.json.gz"
    if p_ni.exists():
        d = json.loads(gzip.open(p_ni, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_ni_loteria_nacional"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_number") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix) and int(tix) <= 59999:
                dno = str(row.get("draw_number") or "")
                all_draws.append({
                    "draw_id": make_draw_id("ni_loteria_nacional", dt_iso, dno or 1),
                    "game_id": "ni_loteria_nacional",
                    "iso2": "NI",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": dno,
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": "",
                    "jackpot_local": row.get("prize_nio"),
                    "jackpot_currency": "NIO",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Nicaragua Loteria Nacional Official Sorteo Ordinario PDF Lists (loterianacional.com.ni)",
            "https://loterianacional.com.ni/sorteo/", p_ni,
            "Official Public Draw Results (Facts) via Loteria Nacional de Nicaragua",
            "public_facts_only", cnt, "Official 5-digit Premio Mayor tickets cross-validated via terminaciones.",
        ))

    # -----------------------------------------------------------------------
    # C. BOLIVIA LONABOL & RUSSIA RUSSIAN LOTTO (bo_ru_icons/)
    # -----------------------------------------------------------------------
    br_dir = RAW_ROOT / "bo_ru_icons"

    p_bo = br_dir / "bo_lonabol_loteria.json.gz"
    if p_bo.exists():
        d = json.loads(gzip.open(p_bo, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_bo_lonabol_loteria"
        cnt = 0
        seq_bo: dict[str, int] = defaultdict(int)
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            tix = (row.get("ticket_number") or "").strip()
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and re.match(r"^\d{5}$", tix):
                seq_bo[dt_iso] += 1
                lbl = row.get("region_label") or ""
                all_draws.append({
                    "draw_id": make_draw_id("bo_lonabol_loteria", dt_iso, seq_bo[dt_iso]),
                    "game_id": "bo_lonabol_loteria",
                    "iso2": "BO",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": "",
                    "main_numbers": "",
                    "main_numbers_drawn_order": "",
                    "bonus_numbers": "",
                    "ticket_number_str": tix,
                    "extra_label": json.dumps({"title": row.get("title", ""), "region": lbl}, ensure_ascii=False),
                    "jackpot_local": row.get("prize_bob"),
                    "jackpot_currency": "BOB",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Bolivia LONABOL Loteria Nacional Premio Mayor Archive (loto-resultados.com)",
            "https://loto-resultados.com/bolivia/lonabol/", p_bo,
            "Official Public Draw Results (Facts) via loto-resultados.com",
            "public_facts_only", cnt, "Official Bolivia LONABOL 5-digit Premio Mayor draws with BOB prizes.",
        ))

    p_ru = br_dir / "ru_russian_lotto.json.gz"
    if p_ru.exists():
        d = json.loads(gzip.open(p_ru, "rt", encoding="utf-8").read())
        sid = f"{AGENT_SLUG}_ru_russian_lotto"
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            sorted_b = [int(x) for x in row.get("drawn_sorted", []) if 1 <= int(x) <= 90]
            order_b = [int(x) for x in row.get("drawn_order", []) if 1 <= int(x) <= 90]
            rem = [int(x) for x in row.get("remaining_kegs", []) if 1 <= int(x) <= 90]
            tid = str(row.get("tirazh", ""))
            if re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso) and 80 <= len(sorted_b) <= 89:
                all_draws.append({
                    "draw_id": make_draw_id("ru_russian_lotto", dt_iso, tid or 1),
                    "game_id": "ru_russian_lotto",
                    "iso2": "RU",
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": tid,
                    "main_numbers": json_int_list(sorted_b, sort=True),
                    "main_numbers_drawn_order": json_int_list(order_b, sort=False) if len(order_b) == len(sorted_b) else "",
                    "bonus_numbers": "",
                    "ticket_number_str": "",
                    "extra_label": json.dumps({"remaining_kegs": sorted(rem), "n_drawn": len(sorted_b)}, ensure_ascii=False),
                    "jackpot_local": row.get("jackpot_rub"),
                    "jackpot_currency": "RUB",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        manifest_rows.append(build_source_entry(
            sid, AGENT_SLUG,
            "Russia Stoloto Russian Lotto (90-Ball Bingo) Draw Archive Tirazh 1450-1910 (vseloto.ru)",
            "https://vseloto.ru/russkoe-loto/", p_ru,
            "Official Public Draw Results (Facts) via vseloto.ru",
            "public_facts_only", cnt, "90-ball bingo keg draw sequences, remaining kegs in bag, and RUB Superprizes.",
        ))

    # -----------------------------------------------------------------------
    # D. LOTTERYGURU ARCHIVES (lotteryguru/*.json.gz)
    # -----------------------------------------------------------------------
    lg_dir = RAW_ROOT / "lotteryguru"
    for p in sorted(lg_dir.glob("*.json.gz")):
        key = p.name.removesuffix(".json.gz")
        if key in EXCLUDED_LG_KEYS or key not in GAME_SPECS:
            continue
        spec = GAME_SPECS[key]
        (gid, op_id, iso2, gname, mech, ccy, k, n, mn, mx, m, b, same_pool, b_min, b_max, is_fl, freq, ctx) = spec
        d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
        url = d.get("url", f"https://lotteryguru.com/{key}")
        sid = f"{AGENT_SLUG}_lg_{key}"
        g_row, r_row = make_game_and_regime(
            gid, op_id, iso2, gname, mech, ccy, k, n, mn, mx, m, b, same_pool, b_min, b_max,
            is_flagship=is_fl, draw_freq=freq, effective_from="1995-01-01", context=ctx, source_url=url,
        )
        cnt = 0
        seq_map: dict[str, int] = defaultdict(int)
        for ent in d.get("entries", []):
            dt_iso = parse_lg_date(ent.get("date_str", ""))
            if not dt_iso:
                continue
            jp_val = parse_simple_money(ent.get("extra_text", "")) if ent.get("extra_text") else None
            for grp in ent.get("groups", []):
                main_raw = [x["val"] for x in grp if not x.get("rev")]
                bon_raw = [x["val"] for x in grp if x.get("rev")]
                if not all(v.isdigit() for v in main_raw):
                    continue
                main_ints = [int(v) for v in main_raw]
                if len(main_ints) != k:
                    continue
                if any(v < mn or v > mx for v in main_ints):
                    continue
                if mech in ("matrix_draw", "keno_style") and len(set(main_ints)) != k:
                    continue

                # Handle bonus balls vs non-numeric letter/multiplier extras
                bon_ints: list[int] = []
                extra_dict: dict[str, Any] = {}
                if m > 0:
                    bon_digits = [int(v) for v in bon_raw if v.isdigit()]
                    if len(bon_digits) != m:
                        continue
                    if b_min is not None and b_max is not None and any(v < b_min or v > b_max for v in bon_digits):
                        continue
                    bon_ints = bon_digits
                elif bon_raw:
                    # e.g. gd_lotto letter "N", ag_lucky_pick multiplier "3"
                    extra_dict["extra_ball_or_multiplier"] = bon_raw[0]

                seq_map[dt_iso] += 1
                tix_str = "".join(str(x) for x in main_ints) if mech == "digits_draw" else ""
                all_draws.append({
                    "draw_id": make_draw_id(gid, dt_iso, seq_map[dt_iso]),
                    "game_id": gid,
                    "iso2": iso2,
                    "draw_date": dt_iso,
                    "draw_year": int(dt_iso[:4]),
                    "draw_number": "",
                    "main_numbers": json_int_list(main_ints, sort=True),
                    "main_numbers_drawn_order": json_int_list(main_ints, sort=False) if mech == "digits_draw" else "",
                    "bonus_numbers": json_int_list(bon_ints, sort=True) if bon_ints else "",
                    "ticket_number_str": tix_str,
                    "extra_label": json.dumps(extra_dict, ensure_ascii=False) if extra_dict else "",
                    "jackpot_local": jp_val if seq_map[dt_iso] == 1 else None,
                    "jackpot_currency": ccy if jp_val else "",
                    "jackpot_winners": None,
                    "total_prize_pool_local": None,
                    "source_id": sid,
                })
                cnt += 1
        if cnt > 0:
            register_new_game(g_row, r_row)
            manifest_rows.append(build_source_entry(
                sid, AGENT_SLUG, f"{gname} Historical Results (LotteryGuru)", url, p,
                "Official Public Draw Results (Facts) via LotteryGuru", "public_facts_only", cnt,
                f"{cnt} validated draws parsed from LotteryGuru archive.",
            ))

    # -----------------------------------------------------------------------
    # E. MAGAYO ARCHIVES (magayo/*.json.gz)
    # -----------------------------------------------------------------------
    mg_dir = RAW_ROOT / "magayo"
    for p in sorted(mg_dir.glob("*.json.gz")):
        key = p.name.removesuffix(".json.gz")
        if key not in GAME_SPECS:
            continue
        spec = GAME_SPECS[key]
        (gid, op_id, iso2, gname, mech, ccy, k, n, mn, mx, m, b, same_pool, b_min, b_max, is_fl, freq, ctx) = spec
        d = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
        url = d.get("url", f"https://www.magayo.com/{key}")
        sid = f"{AGENT_SLUG}_magayo_{key}"
        g_row, r_row = make_game_and_regime(
            gid, op_id, iso2, gname, mech, ccy, k, n, mn, mx, m, b, same_pool, b_min, b_max,
            is_flagship=is_fl, draw_freq=freq, effective_from="1995-01-01", context=ctx, source_url=url,
        )
        cnt = 0
        for row in d.get("draws", []):
            dt_iso = row.get("draw_date", "")
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", dt_iso):
                continue
            main_ints = [int(x) for x in row.get("main", [])]
            bon_ints = [int(x) for x in row.get("bonus", [])]
            if len(main_ints) != k:
                continue
            if any(v < mn or v > mx for v in main_ints):
                continue
            # Allow repeats on digits_draw and 3/100 hn_pega_3_2100
            if mech in ("matrix_draw", "keno_style") and gid != "hn_pega_3_2100" and len(set(main_ints)) != k:
                continue
            if m > 0:
                if len(bon_ints) != m:
                    continue
                if b_min is not None and b_max is not None and any(v < b_min or v > b_max for v in bon_ints):
                    continue
            else:
                bon_ints = []

            extra = row.get("extra") or {}
            tix_str = "".join(str(x) for x in main_ints) if mech == "digits_draw" else ""
            all_draws.append({
                "draw_id": make_draw_id(gid, dt_iso, 1),
                "game_id": gid,
                "iso2": iso2,
                "draw_date": dt_iso,
                "draw_year": int(dt_iso[:4]),
                "draw_number": "",
                "main_numbers": json_int_list(main_ints, sort=True),
                "main_numbers_drawn_order": json_int_list(main_ints, sort=False) if mech == "digits_draw" else "",
                "bonus_numbers": json_int_list(bon_ints, sort=True) if bon_ints else "",
                "ticket_number_str": tix_str,
                "extra_label": json.dumps(extra, ensure_ascii=False) if extra else "",
                "jackpot_local": None,
                "jackpot_currency": "",
                "jackpot_winners": None,
                "total_prize_pool_local": None,
                "source_id": sid,
            })
            cnt += 1
        if cnt > 0:
            register_new_game(g_row, r_row)
            manifest_rows.append(build_source_entry(
                sid, AGENT_SLUG, f"{gname} Historical Results (Magayo)", url, p,
                "Official Public Draw Results (Facts) via Magayo", "public_facts_only", cnt,
                f"{cnt} validated draws parsed from Magayo open archive.",
            ))

    # -----------------------------------------------------------------------
    # F. Deduplicate & Stage Tables
    # -----------------------------------------------------------------------
    draws_df = pd.DataFrame(all_draws)
    before_dedup = len(draws_df)
    draws_df = draws_df.drop_duplicates(subset=["draw_id"], keep="first")
    draws_df = draws_df.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    ).sort_values(["iso2", "game_id", "draw_date", "draw_id"]).reset_index(drop=True)

    # Filter operators to ONLY those referenced by our staged games and not already in curated operators.csv
    used_ops = {g["operator_id"] for g in new_games.values()}
    staged_ops = [op for op in NEW_OPERATORS if op["operator_id"] in used_ops and op["operator_id"] not in curated_ops]

    # Sanity-check every iso2 is in curated countries.csv!
    bad_iso = set(draws_df["iso2"].unique()) - curated_iso
    if bad_iso:
        raise RuntimeError(f"Invalid iso2 not in data/curated/countries.csv: {bad_iso}")

    # Write staged tables strictly inside data/staged/agent_w4_world_new_countries_draws/
    if staged_ops:
        write_staged_table(AGENT_SLUG, "operators", staged_ops, as_parquet=False)
    write_staged_table(AGENT_SLUG, "games", sorted(new_games.values(), key=lambda x: (x["iso2"], x["game_id"])), as_parquet=False)
    write_staged_table(AGENT_SLUG, "game_rule_regimes", sorted(new_regimes.values(), key=lambda x: (x["game_id"], x["regime_id"])), as_parquet=False)
    write_staged_table(AGENT_SLUG, "draws", draws_df, as_parquet=True)
    write_staged_table(AGENT_SLUG, "sources_manifest", sorted(manifest_rows, key=lambda x: x["source_id"]), as_parquet=False)

    print("=== Step 4 Complete: Staged Tables Written ===", flush=True)
    print(f"  operators.csv         : {len(staged_ops)} new operators", flush=True)
    print(f"  games.csv             : {len(new_games)} new games", flush=True)
    print(f"  game_rule_regimes.csv : {len(new_regimes)} regimes", flush=True)
    print(f"  draws.parquet         : {len(draws_df):,} draws (deduped from {before_dedup:,}) across {draws_df['game_id'].nunique()} games & {draws_df['iso2'].nunique()} countries", flush=True)
    print(f"  sources_manifest.csv  : {len(manifest_rows)} SHA-256 verified raw sources", flush=True)


if __name__ == "__main__":
    main()
