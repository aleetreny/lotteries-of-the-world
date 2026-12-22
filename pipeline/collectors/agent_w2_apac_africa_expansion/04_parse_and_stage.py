"""Step 4: Parse all Wave 2 raw archives, validate 100% against game_rule_regimes, deduplicate
against Wave 1 DuckDB (read-only), and write staged tables for agent_w2_apac_africa_expansion."""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import (
    DATA_CURATED,
    DATA_DB,
    DATA_RAW,
    build_source_entry,
    json_int_list,
    make_draw_id,
    write_staged_table,
)

AGENT_SLUG = "agent_w2_apac_africa_expansion"
RAW_DIR = DATA_RAW / AGENT_SLUG

MONTH_EN = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
MONTH_FR = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5,
    "juin": 6, "juillet": 7, "août": 8, "aout": 8, "septembre": 9,
    "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12,
}
MONTH_RU = {
    "января": 1, "февраля": 2, "марта": 3, "апреля": 4, "мая": 5, "июня": 6,
    "июля": 7, "августа": 8, "сентября": 9, "октября": 10, "ноября": 11, "декабря": 12,
}
MONTH_TH = {
    "มกราคม": 1, "กุมภาพันธ์": 2, "มีนาคม": 3, "เมษายน": 4, "พฤษภาคม": 5, "มิถุนายน": 6,
    "กรกฎาคม": 7, "สิงหาคม": 8, "กันยายน": 9, "ตุลาคม": 10, "พฤศจิกายน": 11, "ธันวาคม": 12,
}


def valid_iso_date(s: str) -> bool:
    if not s or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return False
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def parse_dmy_slash(s: str) -> str:
    s = s.strip()
    m = re.fullmatch(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", s)
    if not m:
        return ""
    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
    out = f"{y:04d}-{mo:02d}-{d:02d}"
    return out if valid_iso_date(out) else ""


def parse_en_date(s: str) -> str:
    s = s.strip()
    # "19 Dec 2026" or "Saturday, 19 December 2026" or "Friday Dec 18, 2026"
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", s)
    if m:
        d, mon, y = int(m.group(1)), MONTH_EN.get(m.group(2).lower()), int(m.group(3))
        if mon:
            out = f"{y:04d}-{mon:02d}-{d:02d}"
            return out if valid_iso_date(out) else ""
    m = re.search(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})", s)
    if m:
        mon, d, y = MONTH_EN.get(m.group(1).lower()), int(m.group(2)), int(m.group(3))
        if mon:
            out = f"{y:04d}-{mon:02d}-{d:02d}"
            return out if valid_iso_date(out) else ""
    return ""


def parse_float(v: Any) -> float | None:
    if v is None:
        return None
    s = re.sub(r"[^\d.\-]", "", str(v))
    if not s or s in {"-", "."}:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def parse_int(v: Any) -> int | None:
    if v is None:
        return None
    s = re.sub(r"[^\d\-]", "", str(v))
    if not s or s == "-":
        return None
    try:
        return int(s)
    except ValueError:
        return None


def load_existing_wave1_dates() -> dict[str, set[str]]:
    """Read existing (game_id, draw_date) pairs from DuckDB read-only to prevent Wave 1 overlaps."""
    con = duckdb.connect(str(DATA_DB / "lottery_atlas.duckdb"), read_only=True)
    rows = con.execute("SELECT DISTINCT game_id, draw_date FROM draws").fetchall()
    con.close()
    by_game: dict[str, set[str]] = defaultdict(set)
    for gid, dt in rows:
        by_game[str(gid)].add(str(dt))
    return by_game


def build_new_games_and_regimes() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Define NEW Wave 2 games + their exact regimes (existing Wave 1 games are already in curated/)."""
    new_games: list[dict[str, Any]] = [
        {
            "game_id": "au_weekday_windfall",
            "operator_id": "au_the_lottery_corporation",
            "iso2": "AU",
            "game_name": "Weekday Windfall (formerly Monday & Wednesday Lotto)",
            "native_name": "Weekday Windfall / Millionaire Medley",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1979,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 45,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 8145060,
            "ticket_price_local": 0.65,
            "ticket_price_currency": "AUD",
            "ticket_price_usd": 0.43,
            "nominal_rtp_pct": 60.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 6000000.0,
            "record_jackpot_currency": "AUD",
            "record_jackpot_usd": 3950000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Australia's national 6/45 + 2 supplementary weekday lotto (known as Millionaire Medley in WA). "
                "Evolved continuously from Monday Lotto and Wednesday Lotto (Draws #2508-#4391 in Lotterywest archive, 2006-2024) "
                "and rebranded on May 20, 2024 (Draw #4392) to add Friday draws with up to 6 Division 1 winners of A$1M each."
            ),
            "source_urls": "https://api.lotterywest.wa.gov.au/api/v1/games/5303/results-csv|https://www.thelott.com/weekday-windfall",
        },
        {
            "game_id": "au_super_66",
            "operator_id": "au_the_lottery_corporation",
            "iso2": "AU",
            "game_name": "Super 66 (Australia)",
            "native_name": "Super 66",
            "is_national_flagship": False,
            "mechanic_family": "digits_draw",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1986,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 10,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 1000000,
            "jackpot_odds_denominator": 1000000,
            "ticket_price_local": 1.1,
            "ticket_price_currency": "AUD",
            "ticket_price_usd": 0.72,
            "nominal_rtp_pct": 60.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "AUD",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Weekly Saturday Australian 6-digit ordered add-on draw (000000-999999) run alongside Saturday Lotto "
                "since 1986 across Lotterywest and The Lott jurisdictions (2,094 draws, Draws #553-#4739)."
            ),
            "source_urls": "https://api.lotterywest.wa.gov.au/api/v1/games/2115/results-csv",
        },
        {
            "game_id": "au_cash_3",
            "operator_id": "au_lotterywest",
            "iso2": "AU",
            "game_name": "Lotterywest Cash 3",
            "native_name": "Cash 3",
            "is_national_flagship": False,
            "mechanic_family": "digits_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 1998,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 3,
            "current_main_pool_n": 10,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 1000,
            "jackpot_odds_denominator": 1000,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "AUD",
            "ticket_price_usd": 0.66,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 500.0,
            "record_jackpot_currency": "AUD",
            "record_jackpot_usd": 330.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Daily Western Australian 3-digit numbers draw (000-999) operated continuously by state-owned "
                "Lotterywest since November 9, 1998 (10,270 official draws through Dec 2026)."
            ),
            "source_urls": "https://api.lotterywest.wa.gov.au/api/v1/games/2116/results-csv",
        },
        {
            "game_id": "my_sports_toto_658",
            "operator_id": "my_sports_toto",
            "iso2": "MY",
            "game_name": "Supreme Toto 6/58",
            "native_name": "Supreme Toto 6/58 (好运多多六合彩)",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 2010,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 58,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 40475358,
            "ticket_price_local": 2.0,
            "ticket_price_currency": "MYR",
            "ticket_price_usd": 0.45,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 121730000.0,
            "record_jackpot_currency": "MYR",
            "record_jackpot_usd": 26753846.15,
            "record_jackpot_date": "2025-01-18",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Malaysia's largest-jackpot matrix lotto operated by STM Lottery (Sports Toto) since March 20, 2010 "
                "(6/58, RM8.88M minimum jackpot). Produced Malaysia's all-time record RM121.73M jackpot in January 2025."
            ),
            "source_urls": "https://www.sportstoto.com.my/|https://en.lottolyzer.com/history/malaysia/supreme-toto/page/1/per-page/50/summary-view",
        },
        {
            "game_id": "my_sports_toto_655",
            "operator_id": "my_sports_toto",
            "iso2": "MY",
            "game_name": "Power Toto 6/55",
            "native_name": "Power Toto 6/55 (至尊多多六合彩)",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 2009,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 55,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 28989675,
            "ticket_price_local": 2.0,
            "ticket_price_currency": "MYR",
            "ticket_price_usd": 0.45,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "MYR",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Mid-tier 6/55 pari-mutuel jackpot lotto operated by Sports Toto Malaysia since October 2009 "
                "(RM3M minimum starting jackpot, Wed/Sat/Sun draws)."
            ),
            "source_urls": "https://www.sportstoto.com.my/|https://en.lottolyzer.com/history/malaysia/power-toto/page/1/per-page/50/summary-view",
        },
        {
            "game_id": "my_sports_toto_650",
            "operator_id": "my_sports_toto",
            "iso2": "MY",
            "game_name": "Star Toto 6/50",
            "native_name": "Star Toto 6/50 (多多万字六合彩 6/50)",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 2017,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 50,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 50,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 15890700,
            "ticket_price_local": 2.0,
            "ticket_price_currency": "MYR",
            "ticket_price_usd": 0.45,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "MYR",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Sports Toto Malaysia 6/50 + 1 bonus ball lotto launched October 21, 2017 (replacing Mega Toto 6/52), "
                "awarding Jackpot 1 for 6/50 and Jackpot 2 for 5+Bonus."
            ),
            "source_urls": "https://www.sportstoto.com.my/|https://en.lottolyzer.com/history/malaysia/star-toto/page/1/per-page/50/summary-view",
        },
        {
            "game_id": "za_daily_lotto_plus",
            "operator_id": "za_ithuba",
            "iso2": "ZA",
            "game_name": "South Africa Daily Lotto Plus",
            "native_name": "DAILY LOTTO PLUS",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 2025,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 5,
            "current_main_pool_n": 36,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 376992,
            "ticket_price_local": 1.5,
            "ticket_price_currency": "ZAR",
            "ticket_price_usd": 0.08,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "ZAR",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Daily 5/36 add-on draw launched by Ithuba National Lottery on September 21, 2025 (Draw #2382), "
                "giving South African Daily Lotto players a second nightly must-be-won rolldown jackpot draw."
            ),
            "source_urls": "https://www.africanlottery.net/download/sa_daily_lotto_plus.csv|https://www.lottery.co.za/daily-lotto-plus/results/2026",
        },
        {
            "game_id": "mt_lotto",
            "operator_id": "mt_national_lottery",
            "iso2": "MT",
            "game_name": "Malta National Lotto (5/90)",
            "native_name": "Lotto (Malta)",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1922,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 90,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 43949268,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": None,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": None,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Historic Maltese 5/90 fixed-odds lottery descended from the Genoese/Italian Lotto tradition "
                "(est. 1922 under British administration, now operated by National Lottery plc / IZI Group); "
                "draws 5 ordered balls from 1-90 every Tuesday and Saturday."
            ),
            "source_urls": "https://www.lottery.mt|https://www.lotterytexts.com/malta/lotto",
        },
        {
            "game_id": "ke_lotto",
            "operator_id": "ke_nlb",
            "iso2": "KE",
            "game_name": "Kenya Lotto (Daily 6/40)",
            "native_name": "Lotto Kenya (Daily)",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 2015,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_daily",
            "current_main_pick_k": 6,
            "current_main_pool_n": 40,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 3838380,
            "ticket_price_local": 50.0,
            "ticket_price_currency": "KES",
            "ticket_price_usd": 0.39,
            "nominal_rtp_pct": None,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 100000000.0,
            "record_jackpot_currency": "KES",
            "record_jackpot_usd": 775000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Kenya's high-frequency 6/40 (00-39) twice-daily mobile-money (M-Pesa) draw lottery regulated by "
                "the Betting Control and Licensing Board (BCLB)."
            ),
            "source_urls": "https://lotteryguru.com/kenya-lottery-results/ke-lotto-daily/ke-lotto-daily-results-history",
        },
        {
            "game_id": "ke_lotto_mega_jackpot",
            "operator_id": "ke_nlb",
            "iso2": "KE",
            "game_name": "Kenya Lotto Mega Jackpot (6/40)",
            "native_name": "Lotto Kenya Mega Jackpot",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 2015,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 40,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 3838380,
            "ticket_price_local": 50.0,
            "ticket_price_currency": "KES",
            "ticket_price_usd": 0.39,
            "nominal_rtp_pct": None,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 100000000.0,
            "record_jackpot_currency": "KES",
            "record_jackpot_usd": 775000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Weekly Saturday headline Kenya Lotto 6/40 (00-39) Mega Jackpot draw."
            ),
            "source_urls": "https://lotteryguru.com/kenya-lottery-results/ke-lotto-mega-jackpot/ke-lotto-mega-jackpot-results-history",
        },
        {
            "game_id": "ru_gosloto_5_36",
            "operator_id": "ru_stoloto",
            "iso2": "RU",
            "game_name": "Russia Sportloto 5/36 (Gosloto 5x36)",
            "native_name": "Спортлото 5 из 36",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "digital_rng",
            "launch_year": 2009,
            "end_year": None,
            "status": "active",
            "draw_frequency": "multiple_daily",
            "current_main_pick_k": 5,
            "current_main_pool_n": 36,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 4,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 1507968,
            "ticket_price_local": 70.0,
            "ticket_price_currency": "RUB",
            "ticket_price_usd": 0.72,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "RUB",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "High-frequency Russian state lottery distributed by Stoloto (originally Gosloto 5/36, launched 2009): "
                "draws 5 numbers from 1-36 plus 1 bonus number from 1-4 (1-in-1,507,968 Superprize odds)."
            ),
            "source_urls": "https://www.stoloto.ru|https://lotoarh.org/arhiv/5-iz-36/",
        },
        {
            "game_id": "ru_gosloto_4_20",
            "operator_id": "ru_stoloto",
            "iso2": "RU",
            "game_name": "Russia Sportloto 4/20 (Gosloto 4x20)",
            "native_name": "Спортлото 4 из 20",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 2016,
            "end_year": None,
            "status": "active",
            "draw_frequency": "multiple_daily",
            "current_main_pick_k": 4,
            "current_main_pool_n": 20,
            "current_bonus_pick_m": 4,
            "current_bonus_pool_b": 20,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 23474025,
            "ticket_price_local": 250.0,
            "ticket_price_currency": "RUB",
            "ticket_price_usd": 2.55,
            "nominal_rtp_pct": 67.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 607032698.0,
            "record_jackpot_currency": "RUB",
            "record_jackpot_usd": 6500000.0,
            "record_jackpot_date": "2024-05-12",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Stoloto's flagship symmetric dual-field state lottery launched Dec 31, 2016: draws 4/20 in Field 1 "
                "and 4/20 in Field 2 (1-in-23,474,025 top odds) with Russia's highest statutory 67% payout ratio."
            ),
            "source_urls": "https://www.stoloto.ru|https://lotoarh.org/arhiv/4-iz-20/",
        },
        {
            "game_id": "ru_sportloto_7_49",
            "operator_id": "ru_stoloto",
            "iso2": "RU",
            "game_name": "Russia Sportloto 7/49",
            "native_name": "Спортлото 7 из 49",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 2011,
            "end_year": None,
            "status": "active",
            "draw_frequency": "multiple_daily",
            "current_main_pick_k": 7,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 85900584,
            "ticket_price_local": 50.0,
            "ticket_price_currency": "RUB",
            "ticket_price_usd": 0.51,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "RUB",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Russian state 7/49 lottery distributed by Stoloto (1-in-85,900,584 jackpot odds, Russia's "
                "longest single-drum numerical matrix)."
            ),
            "source_urls": "https://www.stoloto.ru|https://lotoarh.org/arhiv/7-iz-49/",
        },
        {
            "game_id": "cy_lotto",
            "operator_id": "cy_opap_cyprus",
            "iso2": "CY",
            "game_name": "Cyprus Lotto (OPAP 6/49)",
            "native_name": "ΛΟΤΤΟ Κύπρου (OPAP Cyprus)",
            "is_national_flagship": True,
            "mechanic_family": "annuity_matrix",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1990,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": 13983816,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "guaranteed_annuity",
            "record_jackpot_local": 1200000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 1300000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Cyprus national 6/49 lottery operated by OPAP Cyprus (shared draw pool with OPAP Greece); "
                "reformatted in 2023 into a EUR 10,000/month for 10 years annuity top prize."
            ),
            "source_urls": "https://www.opap.gr|https://www.lotterytexts.com/cyprus/lotto",
        },
    ]

    new_regimes: list[dict[str, Any]] = [
        {
            "regime_id": "au_weekday_windfall_r01",
            "game_id": "au_weekday_windfall",
            "effective_from": "2006-05-01",
            "effective_to": "2024-05-15",
            "main_pick_k": 6, "main_pool_n": 45, "main_min_val": 1, "main_max_val": 45,
            "bonus_pick_m": 2, "bonus_pool_b": 45, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 45,
            "ticket_space_size": None, "jackpot_odds_denominator": 8145060, "ticket_price_local": 0.6, "currency_code": "AUD",
            "change_notes": "Monday & Wednesday Lotto era (Draws #2508-#4391): 6/45 + 2 supplementary balls, Mon & Wed draws.",
            "source_url": "https://api.lotterywest.wa.gov.au/api/v1/games/5128/results-csv",
        },
        {
            "regime_id": "au_weekday_windfall_r02",
            "game_id": "au_weekday_windfall",
            "effective_from": "2024-05-20",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 45, "main_min_val": 1, "main_max_val": 45,
            "bonus_pick_m": 2, "bonus_pool_b": 45, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 45,
            "ticket_space_size": None, "jackpot_odds_denominator": 8145060, "ticket_price_local": 0.65, "currency_code": "AUD",
            "change_notes": "Rebranded Weekday Windfall (Millionaire Medley in WA) on 2024-05-20 (Draw #4392+): expanded to Mon/Wed/Fri with 6/45 + 2 supp.",
            "source_url": "https://api.lotterywest.wa.gov.au/api/v1/games/5303/results-csv",
        },
        {
            "regime_id": "au_super_66_r01",
            "game_id": "au_super_66",
            "effective_from": "1986-11-08",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 10, "main_min_val": 0, "main_max_val": 9,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": 1000000, "jackpot_odds_denominator": 1000000, "ticket_price_local": 1.1, "currency_code": "AUD",
            "change_notes": "Continuous weekly 6-digit ordered add-on draw (000000-999999).",
            "source_url": "https://api.lotterywest.wa.gov.au/api/v1/games/2115/results-csv",
        },
        {
            "regime_id": "au_cash_3_r01",
            "game_id": "au_cash_3",
            "effective_from": "1998-11-09",
            "effective_to": None,
            "main_pick_k": 3, "main_pool_n": 10, "main_min_val": 0, "main_max_val": 9,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": 1000, "jackpot_odds_denominator": 1000, "ticket_price_local": 1.0, "currency_code": "AUD",
            "change_notes": "Continuous daily 3-digit draw (000-999) since Draw #1 (1998-11-09).",
            "source_url": "https://api.lotterywest.wa.gov.au/api/v1/games/2116/results-csv",
        },
        {
            "regime_id": "my_sports_toto_658_r01",
            "game_id": "my_sports_toto_658",
            "effective_from": "2010-03-20",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 58, "main_min_val": 1, "main_max_val": 58,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 40475358, "ticket_price_local": 2.0, "currency_code": "MYR",
            "change_notes": "Unchanged 6/58 matrix since launch (Draw #3321, 2010-03-20).",
            "source_url": "https://en.lottolyzer.com/history/malaysia/supreme-toto/page/1/per-page/50/summary-view",
        },
        {
            "regime_id": "my_sports_toto_655_r01",
            "game_id": "my_sports_toto_655",
            "effective_from": "2009-10-31",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 55, "main_min_val": 1, "main_max_val": 55,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 28989675, "ticket_price_local": 2.0, "currency_code": "MYR",
            "change_notes": "Unchanged 6/55 matrix since launch (Draw #3252, 2009-10-31).",
            "source_url": "https://en.lottolyzer.com/history/malaysia/power-toto/page/1/per-page/50/summary-view",
        },
        {
            "regime_id": "my_sports_toto_650_r01",
            "game_id": "my_sports_toto_650",
            "effective_from": "2017-10-21",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 50, "main_min_val": 1, "main_max_val": 50,
            "bonus_pick_m": 1, "bonus_pool_b": 50, "bonus_from_same_pool": True, "bonus_min_val": 1, "bonus_max_val": 50,
            "ticket_space_size": None, "jackpot_odds_denominator": 15890700, "ticket_price_local": 2.0, "currency_code": "MYR",
            "change_notes": "Unchanged 6/50 + 1 bonus ball (same drum) since launch (Draw #4671, 2017-10-21).",
            "source_url": "https://en.lottolyzer.com/history/malaysia/star-toto/page/1/per-page/50/summary-view",
        },
        {
            "regime_id": "za_daily_lotto_plus_r01",
            "game_id": "za_daily_lotto_plus",
            "effective_from": "2025-09-21",
            "effective_to": None,
            "main_pick_k": 5, "main_pool_n": 36, "main_min_val": 1, "main_max_val": 36,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 376992, "ticket_price_local": 1.5, "currency_code": "ZAR",
            "change_notes": "Daily 5/36 add-on rolldown draw launched Sept 21, 2025 (Draw #2382).",
            "source_url": "https://www.africanlottery.net/download/sa_daily_lotto_plus.csv",
        },
        {
            "regime_id": "mt_lotto_r01",
            "game_id": "mt_lotto",
            "effective_from": "1922-01-01",
            "effective_to": None,
            "main_pick_k": 5, "main_pool_n": 90, "main_min_val": 1, "main_max_val": 90,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 43949268, "ticket_price_local": 1.0, "currency_code": "EUR",
            "change_notes": "Classic Maltese 5/90 fixed-odds lottery drawn in sequence.",
            "source_url": "https://www.lotterytexts.com/malta/lotto",
        },
        {
            "regime_id": "ke_lotto_r01",
            "game_id": "ke_lotto",
            "effective_from": "2015-01-01",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 40, "main_min_val": 0, "main_max_val": 39,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 3838380, "ticket_price_local": 50.0, "currency_code": "KES",
            "change_notes": "Kenya Daily Lotto 6/40 (00-39) twice-daily RNG draws.",
            "source_url": "https://lotteryguru.com/kenya-lottery-results/ke-lotto-daily/ke-lotto-daily-results-history",
        },
        {
            "regime_id": "ke_lotto_mega_jackpot_r01",
            "game_id": "ke_lotto_mega_jackpot",
            "effective_from": "2015-01-01",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 40, "main_min_val": 0, "main_max_val": 39,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 3838380, "ticket_price_local": 50.0, "currency_code": "KES",
            "change_notes": "Kenya Lotto Mega Jackpot 6/40 (00-39) weekly Saturday draw.",
            "source_url": "https://lotteryguru.com/kenya-lottery-results/ke-lotto-mega-jackpot/ke-lotto-mega-jackpot-results-history",
        },
        {
            "regime_id": "ru_gosloto_5_36_r01",
            "game_id": "ru_gosloto_5_36",
            "effective_from": "2009-01-01",
            "effective_to": None,
            "main_pick_k": 5, "main_pool_n": 36, "main_min_val": 1, "main_max_val": 36,
            "bonus_pick_m": 1, "bonus_pool_b": 4, "bonus_from_same_pool": False, "bonus_min_val": 1, "bonus_max_val": 4,
            "ticket_space_size": None, "jackpot_odds_denominator": 1507968, "ticket_price_local": 70.0, "currency_code": "RUB",
            "change_notes": "Stoloto 5/36 + 1/4 bonus ball (separate field).",
            "source_url": "https://lotoarh.org/arhiv/5-iz-36/",
        },
        {
            "regime_id": "ru_gosloto_4_20_r01",
            "game_id": "ru_gosloto_4_20",
            "effective_from": "2016-12-31",
            "effective_to": None,
            "main_pick_k": 4, "main_pool_n": 20, "main_min_val": 1, "main_max_val": 20,
            "bonus_pick_m": 4, "bonus_pool_b": 20, "bonus_from_same_pool": False, "bonus_min_val": 1, "bonus_max_val": 20,
            "ticket_space_size": None, "jackpot_odds_denominator": 23474025, "ticket_price_local": 250.0, "currency_code": "RUB",
            "change_notes": "Stoloto 4/20 dual-field matrix: Field 1 (4/20) in main_numbers + Field 2 (4/20) in bonus_numbers.",
            "source_url": "https://lotoarh.org/arhiv/4-iz-20/",
        },
        {
            "regime_id": "ru_sportloto_7_49_r01",
            "game_id": "ru_sportloto_7_49",
            "effective_from": "2011-01-01",
            "effective_to": None,
            "main_pick_k": 7, "main_pool_n": 49, "main_min_val": 1, "main_max_val": 49,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 85900584, "ticket_price_local": 50.0, "currency_code": "RUB",
            "change_notes": "Stoloto 7/49 single-drum matrix.",
            "source_url": "https://lotoarh.org/arhiv/7-iz-49/",
        },
        {
            "regime_id": "cy_lotto_r01",
            "game_id": "cy_lotto",
            "effective_from": "1990-01-01",
            "effective_to": None,
            "main_pick_k": 6, "main_pool_n": 49, "main_min_val": 1, "main_max_val": 49,
            "bonus_pick_m": 0, "bonus_pool_b": 0, "bonus_from_same_pool": False, "bonus_min_val": None, "bonus_max_val": None,
            "ticket_space_size": None, "jackpot_odds_denominator": 13983816, "ticket_price_local": 1.0, "currency_code": "EUR",
            "change_notes": "Cyprus OPAP Lotto 6/49 matrix.",
            "source_url": "https://www.lotterytexts.com/cyprus/lotto",
        },
    ]
    return new_games, new_regimes


def make_draw_row(
    game_id: str,
    iso2: str,
    draw_date: str,
    source_id: str,
    seq: int | str = 1,
    draw_number: str = "",
    main_nums: list[int] | None = None,
    drawn_order: list[int] | None = None,
    bonus_nums: list[int] | None = None,
    ticket_number_str: str = "",
    extra_label: dict[str, Any] | None = None,
    jackpot_local: float | None = None,
    jackpot_currency: str = "",
    jackpot_winners: int | None = None,
    total_prize_pool_local: float | None = None,
) -> dict[str, Any]:
    return {
        "draw_id": make_draw_id(game_id, draw_date, seq),
        "game_id": game_id,
        "iso2": iso2,
        "draw_date": draw_date,
        "draw_year": int(draw_date[:4]),
        "draw_number": str(draw_number).strip(),
        "main_numbers": json_int_list(main_nums, sort=True) if main_nums is not None else "",
        "main_numbers_drawn_order": json_int_list(drawn_order, sort=False) if drawn_order is not None else "",
        "bonus_numbers": json_int_list(bonus_nums, sort=True) if bonus_nums else "",
        "ticket_number_str": str(ticket_number_str).strip(),
        "extra_label": json.dumps(extra_label, ensure_ascii=False, separators=(",", ":")) if extra_label else "",
        "jackpot_local": jackpot_local,
        "jackpot_currency": jackpot_currency if jackpot_local is not None else "",
        "jackpot_winners": jackpot_winners,
        "total_prize_pool_local": total_prize_pool_local,
        "source_id": source_id,
    }


# ==============================================================================
# PARSERS PER COUNTRY / SOURCE
# ==============================================================================

def parse_australia(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []

    def read_lw_csv(rel_path: str) -> tuple[list[str], list[dict[str, str]]]:
        p = RAW_DIR / rel_path
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return list(reader.fieldnames or []), list(reader)

    # 1-4: Extend existing AU games (oz_lotto, powerball, saturday_lotto, set_for_life)
    lw_specs = [
        ("au_oz_lotto", "au/lw_5130_oz_lotto.csv", f"{AGENT_SLUG}_au_lw_oz_lotto", True),
        ("au_powerball", "au/lw_5132_powerball.csv", f"{AGENT_SLUG}_au_lw_powerball", True),
        ("au_saturday_lotto", "au/lw_5127_saturday_lotto.csv", f"{AGENT_SLUG}_au_lw_saturday_lotto", True),
        ("au_set_for_life", "au/lw_5237_set_for_life.csv", f"{AGENT_SLUG}_au_lw_set_for_life", True),
    ]
    for gid, rel, sid, skip_existing in lw_specs:
        fields, rows = read_lw_csv(rel)
        win_cols = [c for c in fields if c.startswith("Winning Number")]
        bonus_cols = [c for c in fields if "Supplementary" in c or "Powerball" in c or "Bonus" in c]
        for r in rows:
            dt = parse_dmy_slash(r.get("Draw date", ""))
            if not dt:
                continue
            if skip_existing and dt in existing[gid]:
                continue
            mains = [int(r[c]) for c in win_cols if r.get(c, "").strip().isdigit()]
            bonuses = [int(r[c]) for c in bonus_cols if r.get(c, "").strip().isdigit()]
            if not mains:
                continue
            d1_pool = parse_float(r.get("Division 1 prize pool"))
            d1_each = parse_float(r.get("Division 1 prize"))
            d1_win = parse_int(r.get("Division 1 winners"))
            extra = {"div1_per_winner_aud": d1_each} if d1_each and d1_each > 0 else None
            draws.append(
                make_draw_row(
                    gid, "AU", dt, sid,
                    draw_number=r.get("Draw number", ""),
                    main_nums=mains, drawn_order=mains, bonus_nums=bonuses,
                    extra_label=extra,
                    jackpot_local=d1_pool if d1_pool and d1_pool > 0 else None,
                    jackpot_currency="AUD",
                    jackpot_winners=d1_win,
                )
            )

    # 5: NEW au_weekday_windfall (Monday Lotto + Wednesday Lotto + Millionaire Medley/Weekday Windfall)
    ww_files = [
        ("au/lw_5128_monday_lotto.csv", f"{AGENT_SLUG}_au_lw_monday_lotto", "Monday Lotto"),
        ("au/lw_5129_wednesday_lotto.csv", f"{AGENT_SLUG}_au_lw_wednesday_lotto", "Wednesday Lotto"),
        ("au/lw_5303_millionaire_medley_weekday_windfall.csv", f"{AGENT_SLUG}_au_lw_weekday_windfall", "Weekday Windfall"),
    ]
    seen_ww: set[str] = set()
    for rel, sid, brand in ww_files:
        fields, rows = read_lw_csv(rel)
        win_cols = [c for c in fields if c.startswith("Winning Number")]
        bonus_cols = [c for c in fields if "Supplementary" in c]
        for r in rows:
            dt = parse_dmy_slash(r.get("Draw date", ""))
            if not dt or dt in seen_ww:
                continue
            mains = [int(r[c]) for c in win_cols if r.get(c, "").strip().isdigit()]
            bonuses = [int(r[c]) for c in bonus_cols if r.get(c, "").strip().isdigit()]
            if len(mains) != 6 or len(bonuses) != 2:
                continue
            seen_ww.add(dt)
            d1_pool = parse_float(r.get("Division 1 prize pool"))
            d1_win = parse_int(r.get("Division 1 winners"))
            draws.append(
                make_draw_row(
                    "au_weekday_windfall", "AU", dt, sid,
                    draw_number=r.get("Draw number", ""),
                    main_nums=mains, drawn_order=mains, bonus_nums=bonuses,
                    extra_label={"brand_era": brand},
                    jackpot_local=d1_pool if d1_pool and d1_pool > 0 else None,
                    jackpot_currency="AUD",
                    jackpot_winners=d1_win,
                )
            )

    # 6: NEW au_super_66 (6 digits)
    fields, rows = read_lw_csv("au/lw_2115_super66.csv")
    win_cols = [c for c in fields if c.startswith("Winning Number") or c.startswith("Number")]
    seen_s66: set[str] = set()
    for r in rows:
        dt = parse_dmy_slash(r.get("Draw date", ""))
        if not dt or dt in seen_s66:
            continue
        digs = [int(r[c]) for c in win_cols if r.get(c, "").strip().isdigit()]
        if len(digs) != 6:
            continue
        seen_s66.add(dt)
        tstr = "".join(str(x) for x in digs)
        d1_pool = parse_float(r.get("Division 1 prize pool"))
        d1_win = parse_int(r.get("Division 1 winners"))
        draws.append(
            make_draw_row(
                "au_super_66", "AU", dt, f"{AGENT_SLUG}_au_lw_super66",
                draw_number=r.get("Draw number", ""),
                main_nums=digs, drawn_order=digs, ticket_number_str=tstr,
                jackpot_local=d1_pool if d1_pool and d1_pool > 0 else None,
                jackpot_currency="AUD",
                jackpot_winners=d1_win,
            )
        )

    # 7: NEW au_cash_3 (3 digits)
    fields, rows = read_lw_csv("au/lw_2116_cash3.csv")
    win_cols = [c for c in fields if c.startswith("Winning Number") or c.startswith("Number")]
    seen_c3: set[str] = set()
    for r in rows:
        dt = parse_dmy_slash(r.get("Draw date", ""))
        if not dt or dt in seen_c3:
            continue
        digs = [int(r[c]) for c in win_cols if r.get(c, "").strip().isdigit()]
        if len(digs) != 3:
            continue
        seen_c3.add(dt)
        tstr = "".join(str(x) for x in digs)
        draws.append(
            make_draw_row(
                "au_cash_3", "AU", dt, f"{AGENT_SLUG}_au_lw_cash3",
                draw_number=r.get("Draw number", ""),
                main_nums=digs, drawn_order=digs, ticket_number_str=tstr,
            )
        )

    return draws


def parse_thailand(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    seen: set[str] = set(existing["th_glo_lottery"])

    # 1. huayreview CC-BY-4.0 (2010-2026) — richest & highest priority for 2025-2026 & any 2010-2024 gaps
    p_hr = RAW_DIR / "th/huayreview_thai_lottery_results.csv"
    with p_hr.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            dt = str(r.get("draw_date", "")).strip()
            fp = re.sub(r"\D", "", str(r.get("first_prize", "")))
            if not valid_iso_date(dt) or len(fp) != 6 or dt in seen:
                continue
            seen.add(dt)
            digs = [int(c) for c in fp]
            f3 = [x.strip() for x in str(r.get("front_three_digits", "")).split(";") if x.strip()]
            b3 = [x.strip() for x in str(r.get("last_three_digits", "")).split(";") if x.strip()]
            l2 = str(r.get("last_two_digits", "")).strip()
            extra = {"last_2_digits": l2, "front_3_digits": f3, "back_3_digits": b3}
            draws.append(
                make_draw_row(
                    "th_glo_lottery", "TH", dt, f"{AGENT_SLUG}_th_glo_huayreview_hf",
                    main_nums=digs, drawn_order=digs, ticket_number_str=fp, extra_label=extra,
                )
            )

    # 2. zugetor 1995-2016 (extends back 12 years to 1995-01-16!)
    p_zg = RAW_DIR / "th/zugetor_thLotto_38_59.csv"
    with p_zg.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            try:
                d = int(r["day"])
                m = int(r["month"])
                y_be = int(r["year"])
                y_ce = y_be - 543
                dt = f"{y_ce:04d}-{m:02d}-{d:02d}"
            except Exception:
                continue
            if not valid_iso_date(dt) or dt in seen:
                continue
            fp_raw = re.sub(r"\D", "", str(r.get("first", "")))
            if not fp_raw or len(fp_raw) > 6:
                continue
            fp = fp_raw.zfill(6)
            seen.add(dt)
            digs = [int(c) for c in fp]
            f3 = [str(r.get(k, "")).strip().zfill(3) for k in ("first_3digit_1", "first_3digit_2") if str(r.get(k, "")).strip().isdigit()]
            b3 = [str(r.get(k, "")).strip().zfill(3) for k in ("last_3digit_1", "last_3digit_2") if str(r.get(k, "")).strip().isdigit()]
            l2 = str(r.get("last_2digit_down", "")).strip()
            if l2.isdigit():
                l2 = l2.zfill(2)
            extra = {"last_2_digits": l2, "front_3_digits": f3, "back_3_digits": b3}
            draws.append(
                make_draw_row(
                    "th_glo_lottery", "TH", dt, f"{AGENT_SLUG}_th_glo_zugetor_1995_2016",
                    main_nums=digs, drawn_order=digs, ticket_number_str=fp, extra_label=extra,
                )
            )

    # 3. MyHora BE 2569 (2026) for any 2026 draw beyond huayreview
    p_mh = RAW_DIR / "th/myhora_result_2569.html"
    if p_mh.exists():
        soup = BeautifulSoup(p_mh.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        lines = [ln.strip() for ln in soup.get_text("\n", strip=True).splitlines() if ln.strip()]
        for i, ln in enumerate(lines):
            if not re.fullmatch(r"\d{6}", ln):
                continue
            ctx = " ".join(lines[i + 1 : i + 6])
            m = re.search(r"งวด\s+(\d{1,2})\s+([^\s\d]+)\s+(256\d)", ctx)
            if not m:
                continue
            d, mon_th, y_be = int(m.group(1)), m.group(2), int(m.group(3))
            mon = MONTH_TH.get(mon_th)
            if not mon:
                continue
            dt = f"{y_be - 543:04d}-{mon:02d}-{d:02d}"
            if not valid_iso_date(dt) or dt in seen:
                continue
            seen.add(dt)
            digs = [int(c) for c in ln]
            draws.append(
                make_draw_row(
                    "th_glo_lottery", "TH", dt, f"{AGENT_SLUG}_th_glo_myhora_2569",
                    main_nums=digs, drawn_order=digs, ticket_number_str=ln,
                )
            )

    return draws


def parse_japan() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []

    # 1. Numbers 3 (1994-2026) & Numbers 4 (1994-2026)
    for gid, fn, sid, ndig in [
        ("jp_numbers_3", "jp/mkmode_NUMBERS3_ALL.csv", f"{AGENT_SLUG}_jp_numbers3_mkmode", 3),
        ("jp_numbers_4", "jp/mkmode_NUMBERS4_ALL.csv", f"{AGENT_SLUG}_jp_numbers4_mkmode", 4),
    ]:
        p = RAW_DIR / fn
        raw_txt = p.read_bytes().decode("cp932", errors="replace")
        seen_dt: set[str] = set()
        for row in list(csv.reader(raw_txt.splitlines()))[1:]:
            if len(row) < 4:
                continue
            dno = row[0].strip()
            m_dt = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", row[1].strip())
            if not m_dt:
                continue
            dt = f"{int(m_dt.group(1)):04d}-{int(m_dt.group(2)):02d}-{int(m_dt.group(3)):02d}"
            if not valid_iso_date(dt) or dt in seen_dt:
                continue
            num_raw = re.sub(r"\D", "", row[2])
            if not num_raw or len(num_raw) > ndig:
                continue
            tstr = num_raw.zfill(ndig)
            seen_dt.add(dt)
            digs = [int(c) for c in tstr]
            str_win = parse_int(row[3])
            # Straight payout column: index 8 for Numbers 3 (14 cols), index 7 for Numbers 4 (12 cols)
            str_pay = parse_float(row[8] if ndig == 3 and len(row) > 8 else (row[7] if len(row) > 7 else None))
            sales = parse_float(row[-1])
            extra = {"sales_jpy": sales} if sales and sales > 0 else None
            draws.append(
                make_draw_row(
                    gid, "JP", dt, sid,
                    draw_number=dno,
                    main_nums=digs, drawn_order=digs, ticket_number_str=tstr,
                    extra_label=extra,
                    jackpot_local=str_pay if str_pay and str_pay > 0 else None,
                    jackpot_currency="JPY",
                    jackpot_winners=str_win,
                )
            )

    # 2. Nenmatsu Jumbo (1980-2024 annual 1st prize winning numbers)
    p_nj = RAW_DIR / "jp/jabezadvisory_nenmatsu_jumbo_1980_2025.json"
    nj = json.loads(p_nj.read_text(encoding="utf-8"))
    for page in nj.get("pages", []):
        yr = int(page["year"])
        dt = f"{yr:04d}-12-31"
        txt = page["text"]
        title = page.get("title", "")
        m_dno = re.search(r"第(\d+)回", title + " " + txt[:600])
        dno = f"第{m_dno.group(1)}回" if m_dno else str(yr)
        # Extract section between "等級" / "1等" and "1等の前後賞" / "1等の組違い" / "2等"
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
        # Find indices of exact "1等" rows in the winning numbers table
        winners_1st: list[tuple[str, str, str]] = []  # (prize_str, group_str, num6)
        i = 0
        while i < len(lines):
            if lines[i] == "1等":
                # Gather tokens until next prize tier ("1等の...", "2等", "前後賞")
                chunk = []
                j = i + 1
                while j < len(lines) and j < i + 12:
                    if lines[j] in {"1等", "2等", "3等"} or lines[j].startswith("1等の") or "組違い" in lines[j] or "前後賞" in lines[j]:
                        break
                    chunk.append(lines[j])
                    j += 1
                joined = " ".join(chunk)
                m_num = re.search(r"(\d{6})\s*番?", joined)
                if m_num:
                    num6 = m_num.group(1)
                    prize_txt = chunk[0] if chunk else ""
                    m_grp = re.search(r"(組下1ケタ\s*\d+\s*組|\d+\s*組)", joined)
                    grp = re.sub(r"\s+", "", m_grp.group(1)) if m_grp else ""
                    winners_1st.append((prize_txt, grp, num6))
                i = j
            else:
                i += 1
        # Parse JPY amount helper
        def jp_yen(s: str) -> float | None:
            s = s.replace(",", "").strip()
            m_oku = re.search(r"([\d.]+)億円", s)
            if m_oku:
                return float(m_oku.group(1)) * 1e8
            m_sen = re.search(r"([\d.]+)千万円", s)
            if m_sen:
                return float(m_sen.group(1)) * 1e7
            m_man = re.search(r"([\d.]+)万円", s)
            if m_man:
                return float(m_man.group(1)) * 1e4
            return None

        seen_num: set[tuple[str, str]] = set()
        seq = 1
        for prize_txt, grp, num6 in winners_1st:
            key = (grp, num6)
            if key in seen_num:
                continue
            seen_num.add(key)
            digs = [int(c) for c in num6]
            jp_amt = jp_yen(prize_txt)
            extra = {"group_kumi": grp, "prize_label": prize_txt}
            draws.append(
                make_draw_row(
                    "jp_nenmatsu_jumbo", "JP", dt, f"{AGENT_SLUG}_jp_nenmatsu_jumbo_jabez",
                    seq=seq, draw_number=dno,
                    main_nums=digs, drawn_order=digs, ticket_number_str=num6,
                    extra_label=extra,
                    jackpot_local=jp_amt, jackpot_currency="JPY",
                )
            )
            seq += 1

    return draws


def parse_hong_kong(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    seen = set(existing["hk_mark_six"])
    p = RAW_DIR / "hk/nfd_marksix_2026.html"
    raw = p.read_bytes().decode("big5", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    for tr in soup.select("table tr")[1:]:
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) < 10:
            continue
        yr, md, times = tds[0], tds[1], tds[2]
        m_md = re.fullmatch(r"(\d{1,2})/(\d{1,2})", md)
        if not yr.isdigit() or not m_md or not times.isdigit():
            continue
        dt = f"{int(yr):04d}-{int(m_md.group(1)):02d}-{int(m_md.group(2)):02d}"
        if not valid_iso_date(dt) or dt in seen:
            continue
        nums = [int(x) for x in tds[3:9] if x.isdigit()]
        sp = int(tds[9]) if tds[9].isdigit() else None
        if len(nums) != 6 or sp is None:
            continue
        seen.add(dt)
        draws.append(
            make_draw_row(
                "hk_mark_six", "HK", dt, f"{AGENT_SLUG}_hk_marksix_nfd_2026",
                draw_number=f"{yr[-2:]}/{int(times):03d}",
                main_nums=nums, bonus_nums=[sp],
            )
        )
    return draws


def parse_lottolyzer_ph_and_my(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    ll_manifest = json.loads((RAW_DIR / "lottolyzer_manifest.json").read_text(encoding="utf-8"))
    for item in ll_manifest:
        gid = item["game_id"]
        sid = item["source_id"]
        iso2 = "PH" if gid.startswith("ph_") else "MY"
        has_bonus = (gid == "my_sports_toto_650")
        p = REPO_ROOT / item["local_path"]
        data = json.loads(p.read_text(encoding="utf-8"))
        seen = set(existing.get(gid, set()))
        for row in data.get("rows", []):
            if len(row) < 3:
                continue
            dno_raw = str(row[0]).strip()
            dt = str(row[1]).strip()
            if not valid_iso_date(dt) or dt in seen:
                continue
            nums = [int(x) for x in re.findall(r"\d+", str(row[2]))]
            if len(nums) != 6:
                continue
            bonus: list[int] | None = None
            if has_bonus:
                b_raw = [int(x) for x in re.findall(r"\d+", str(row[3]))] if len(row) > 3 else []
                if len(b_raw) != 1:
                    continue
                bonus = b_raw
            seen.add(dt)
            dno = dno_raw if dno_raw.isdigit() else ""
            draws.append(
                make_draw_row(
                    gid, iso2, dt, sid,
                    draw_number=dno,
                    main_nums=nums, bonus_nums=bonus,
                )
            )
    return draws


def parse_ph_digits_catchup(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    """Extend ph_2d_ez2, ph_3d_swertres, ph_4d_lotto, ph_6d_lotto through Dec 2026 from HF lottotayo (CC-BY-4.0)."""
    draws: list[dict[str, Any]] = []
    df = pd.read_parquet(RAW_DIR / "ph/lottotayo_pcso_draws.parquet")
    gmap = {
        "ez2": ("ph_2d_ez2", 2, 1, 31),
        "swertres": ("ph_3d_swertres", 3, 0, 9),
        "4d": ("ph_4d_lotto", 4, 0, 9),
        "6d": ("ph_6d_lotto", 6, 0, 9),
    }
    sid = f"{AGENT_SLUG}_ph_pcso_lottotayo_hf"
    # Sort chronologically by draw_date, draw_time for clean seq numbering
    df = df[df["game"].isin(gmap.keys())].sort_values(["game", "draw_date", "draw_time"])
    seq_counter: dict[tuple[str, str], int] = defaultdict(int)
    for _, row in df.iterrows():
        gid, k, mn, mx = gmap[str(row["game"])]
        dt = str(row["draw_date"]).strip()
        if not valid_iso_date(dt):
            continue
        # Only emit strictly after Wave 1's end (2026-07-20) or missing dates
        if dt in existing[gid] or dt <= "2026-07-20":
            continue
        nums = [int(x) for x in re.findall(r"\d+", str(row["numbers"]))]
        if len(nums) != k or any(x < mn or x > mx for x in nums):
            continue
        seq_counter[(gid, dt)] += 1
        seq = seq_counter[(gid, dt)]
        tstr = "-".join(f"{x:02d}" for x in nums) if gid == "ph_2d_ez2" else "".join(str(x) for x in nums)
        dtime = str(row.get("draw_time") or "").strip()
        jp = parse_float(row.get("jackpot_php"))
        win = parse_int(row.get("winners"))
        extra = {"draw_time": dtime} if dtime else None
        draws.append(
            make_draw_row(
                gid, "PH", dt, sid,
                seq=seq, main_nums=nums, drawn_order=nums, ticket_number_str=tstr,
                extra_label=extra,
                jackpot_local=jp if jp and jp > 0 else None,
                jackpot_currency="PHP",
                jackpot_winners=win,
            )
        )
    return draws


def parse_malaysia_4d(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    seen: dict[str, set[str]] = {
        "my_da_ma_cai_1plus3d": set(),
        "my_sports_toto_4d": set(),
        "my_magnum_4d": set(existing["my_magnum_4d"]),
    }

    # 1. 4dmoon.com (2024-2026 rich 23-prize records for Da Ma Cai 1+3D, Sports Toto 4D, Magnum 4D catchup)
    p_4d = RAW_DIR / "my/4dmoon_2025_2026.json"
    if p_4d.exists():
        d4 = json.loads(p_4d.read_text(encoding="utf-8"))
        sid = f"{AGENT_SLUG}_my_4dmoon_2024_2026"
        gmap = {
            "damacai": "my_da_ma_cai_1plus3d",
            "sportstoto": "my_sports_toto_4d",
            "magnum": "my_magnum_4d",
        }
        for day in d4.get("days", []):
            dt = day["date"]
            if not valid_iso_date(dt):
                continue
            for gk, gid in gmap.items():
                if gk not in day.get("games", {}) or dt in seen[gid]:
                    continue
                if gid == "my_magnum_4d" and dt <= "2026-08-30":
                    continue
                g = day["games"][gk]
                p1 = g["first"]
                if not re.fullmatch(r"\d{4}", p1):
                    continue
                seen[gid].add(dt)
                digs = [int(c) for c in p1]
                extra = {
                    "first_prize": p1,
                    "second_prize": g["second"],
                    "third_prize": g["third"],
                    "special_count": len(g.get("specials", [])),
                    "consolation_count": len(g.get("consolations", [])),
                }
                draws.append(
                    make_draw_row(
                        gid, "MY", dt, sid,
                        draw_number=g.get("draw_number", ""),
                        main_nums=digs, drawn_order=digs, ticket_number_str=p1,
                        extra_label=extra,
                    )
                )

    # 2. Supplement my_sports_toto_4d with LotteryGuru for any dates missing from 4Dmoon
    p_lg = RAW_DIR / "lotteryguru/my_sports_toto_4d.json"
    if p_lg.exists():
        lg = json.loads(p_lg.read_text(encoding="utf-8"))
        sid = f"{AGENT_SLUG}_lg_my_sports_toto_4d"
        for ent in lg.get("entries", []):
            dt = parse_en_date(ent["date_str"])
            if not dt or dt in seen["my_sports_toto_4d"]:
                continue
            grps = ent.get("groups", [])
            if not grps or len(grps[0]) != 4:
                continue
            vals = [b["val"] for b in grps[0]]
            if not all(v.isdigit() and len(v) == 1 for v in vals):
                continue
            p1 = "".join(vals)
            seen["my_sports_toto_4d"].add(dt)
            digs = [int(c) for c in p1]
            p2 = "".join(b["val"] for b in grps[1]) if len(grps) > 1 and len(grps[1]) == 4 else ""
            p3 = "".join(b["val"] for b in grps[2]) if len(grps) > 2 and len(grps[2]) == 4 else ""
            extra = {"first_prize": p1, "second_prize": p2, "third_prize": p3}
            draws.append(
                make_draw_row(
                    "my_sports_toto_4d", "MY", dt, sid,
                    main_nums=digs, drawn_order=digs, ticket_number_str=p1,
                    extra_label=extra,
                )
            )
    return draws


def parse_india_kerala() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    p = RAW_DIR / "in/keralalotteries_net_draws.json"
    kl = json.loads(p.read_text(encoding="utf-8"))
    sid = f"{AGENT_SLUG}_in_kerala_lottery_draws"
    seen: set[tuple[str, str]] = set()
    seq_by_date: dict[str, int] = defaultdict(int)

    for page in kl.get("pages", []):
        snip = page.get("snippet", "")
        dt = page.get("date_hint", "")
        if not valid_iso_date(dt):
            m_d = re.search(r"Date of Draw[:\s|]*(\d{2})[-./](\d{2})[-./](\d{4})", snip, re.I)
            if m_d:
                dt = f"{m_d.group(3)}-{m_d.group(2)}-{m_d.group(1)}"
        if not valid_iso_date(dt):
            continue
        m_t = re.search(r"(?:1st Prize|First Prize).*?\b([A-Z]{2})\s*(\d{6})\b", snip, re.S | re.I)
        if not m_t:
            continue
        series, num6 = m_t.group(1), m_t.group(2)
        # Extract draw code like BR-111, SS-551, KR-780, BT-85, DL-80, KN-600
        m_code = re.search(r"\b([A-Z]{1,3})[- ](\d{2,4})\b", page.get("index_text", "") + " " + snip[:300])
        dno = f"{m_code.group(1)}-{m_code.group(2)}" if m_code else ""
        key = (dt, num6)
        if key in seen:
            continue
        seen.add(key)
        seq_by_date[dt] += 1
        # Parse INR prize amount if shown in Rs.XX,XX,XX,XXX format
        m_rs = re.search(r"1st Prize[^R\n]*Rs\.?\s*([\d,]+)", snip, re.I)
        jp_inr = parse_float(m_rs.group(1)) if m_rs else None
        digs = [int(c) for c in num6]
        extra = {
            "series": series,
            "ticket_full": f"{series} {num6}",
            "category": page.get("category", ""),
            "draw_label": re.sub(r"\s+", " ", page.get("index_text", ""))[:80],
        }
        draws.append(
            make_draw_row(
                "in_kerala_state_lottery", "IN", dt, sid,
                seq=seq_by_date[dt], draw_number=dno,
                main_nums=digs, drawn_order=digs, ticket_number_str=num6,
                extra_label=extra,
                jackpot_local=jp_inr if jp_inr and jp_inr >= 100000 else None,
                jackpot_currency="INR",
            )
        )
    return draws


def parse_south_africa(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []

    # 1. za_daily_lotto_plus: africanlottery.net CSV (2025-09-21..2026-05-31) + lottery.co.za 2026 (June-Dec 2026)
    seen_dlp: set[str] = set()
    p_af = RAW_DIR / "za/africanlottery_sa_daily_lotto_plus.csv"
    for line in p_af.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = [x.strip() for x in line.split(",") if x.strip()]
        if len(parts) < 7:
            continue
        dno = parts[0].lstrip("0") or "0"
        dt = parse_dmy_slash(parts[1])
        if not dt or dt in seen_dlp:
            continue
        nums = [int(x) for x in parts[2:7] if x.isdigit()]
        if len(nums) != 5:
            continue
        seen_dlp.add(dt)
        meta = ",".join(parts[7:])
        draws.append(
            make_draw_row(
                "za_daily_lotto_plus", "ZA", dt, f"{AGENT_SLUG}_za_daily_lotto_plus_af",
                draw_number=dno, main_nums=nums, drawn_order=nums,
                extra_label={"draw_machine_meta": meta} if meta else None,
            )
        )

    def parse_lcoza(fn: str, gid: str, sid: str, k_main: int, k_bonus: int, skip_dates: set[str]) -> None:
        soup = BeautifulSoup((RAW_DIR / fn).read_text(encoding="utf-8", errors="ignore"), "html.parser")
        for tr in soup.select("table tr"):
            tds = tr.find_all("td")
            if len(tds) < 3:
                continue
            dt = parse_en_date(tds[0].get_text(" ", strip=True))
            if not dt or dt in skip_dates:
                continue
            dno = tds[1].get_text(strip=True)
            mains, bonuses = [], []
            for el in tds[2].select(".result"):
                cls = " ".join(el.get("class") or [])
                val = el.get_text(strip=True)
                if not val.isdigit():
                    continue
                if "bonus" in cls or "powerball-powerball" in cls:
                    bonuses.append(int(val))
                else:
                    mains.append(int(val))
            if len(mains) != k_main or len(bonuses) != k_bonus:
                continue
            skip_dates.add(dt)
            jp = parse_float(tds[3].get_text(" ", strip=True)) if len(tds) > 3 else None
            draws.append(
                make_draw_row(
                    gid, "ZA", dt, sid,
                    draw_number=dno, main_nums=mains, bonus_nums=bonuses if k_bonus else None,
                    jackpot_local=jp if jp and jp > 0 else None, jackpot_currency="ZAR",
                )
            )

    # NOTE (Pre-Zenodo Audit C1/C17): South Africa Daily Lotto Plus ended permanently on 2026-05-31;
    # lottery.co.za redirected its June-Dec 2026 Daily Lotto Plus URL to base Daily Lotto results!
    # Never ingest post-2026-05-31 rows from lottery_co_za_daily_lotto_plus_2026.html into za_daily_lotto_plus.
    parse_lcoza("za/lottery_co_za_lotto_plus_2_2026.html", "za_lotto_plus_2", f"{AGENT_SLUG}_za_lotto_plus_2_2026", 6, 1, set(existing["za_lotto_plus_2"]))
    parse_lcoza("za/lottery_co_za_powerball_plus_2026.html", "za_powerball_plus", f"{AGENT_SLUG}_za_powerball_plus_2026", 5, 1, set(existing["za_powerball_plus"]))
    return draws


def parse_turkey(existing: dict[str, set[str]]) -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    seen = set(existing["tr_super_loto"])
    p = RAW_DIR / "tr/erseler_superloto_2007_2018.json"
    arr = json.loads(p.read_text(encoding="utf-8"))
    sid = f"{AGENT_SLUG}_tr_super_loto_pre2020"
    for obj in arr:
        d = obj.get("data") or {}
        dt = parse_dmy_slash(str(d.get("cekilisTarihi") or ""))
        if not dt or dt >= "2020-08-02" or dt in seen:
            continue
        raw_nums = [int(x) for x in re.findall(r"\d+", str(d.get("rakamlar") or ""))]
        if len(raw_nums) != 6 or any(x < 1 or x > 54 for x in raw_nums):
            continue
        seen.add(dt)
        dno = str(d.get("hafta") or "")
        jp = parse_float(d.get("haftayaDevredenTutar")) or parse_float(d.get("buyukIkramiye"))
        tot_pool = parse_float(d.get("ikramiyeEH"))
        win6 = None
        for b in d.get("bilenKisiler") or []:
            if b.get("tur") == "$6_BILEN":
                win6 = parse_int(b.get("kisiSayisi"))
                if win6 and win6 > 0 and b.get("kisiBasinaDusenIkramiye"):
                    jp = float(b["kisiBasinaDusenIkramiye"]) * win6
        draws.append(
            make_draw_row(
                "tr_super_loto", "TR", dt, sid,
                draw_number=dno, main_nums=raw_nums, drawn_order=raw_nums,
                jackpot_local=jp if jp and jp > 0 else None,
                jackpot_currency="TRY",
                jackpot_winners=win6,
                total_prize_pool_local=tot_pool if tot_pool and tot_pool > 0 else None,
            )
        )
    return draws


def parse_russia() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []

    # 1. ru_gosloto_6_45 from lotodetective CSV (14,985 draws!)
    p645 = RAW_DIR / "ru/lotodetective_6x45_2020_2026.csv"
    seen_645: set[str] = set()
    with p645.open("r", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            dno = str(r.get("draw_number", "")).strip()
            dt_full = str(r.get("draw_date", "")).strip()
            parts = dt_full.split()
            dt = parse_dmy_slash(parts[0]) if parts else ""
            if not dt or not dno or dno in seen_645:
                continue
            nums = [int(r[f"number_{i}"]) for i in range(1, 7) if str(r.get(f"number_{i}", "")).strip().isdigit()]
            if len(nums) != 6:
                continue
            seen_645.add(dno)
            dtime = parts[1] if len(parts) > 1 else ""
            draws.append(
                make_draw_row(
                    "ru_gosloto_6_45", "RU", dt, f"{AGENT_SLUG}_ru_gosloto_6_45_csv",
                    seq=dno, draw_number=dno, main_nums=nums,
                    extra_label={"draw_time": dtime} if dtime else None,
                )
            )

    # 2. ru_gosloto_5_36, ru_gosloto_4_20, ru_sportloto_7_49 from lotoarh.org HTML
    def parse_lotoarh(fn: str, gid: str, sid: str, k_main: int, k_bonus: int) -> None:
        soup = BeautifulSoup((RAW_DIR / fn).read_text(encoding="utf-8", errors="ignore"), "html.parser")
        seen_dno: set[str] = set()
        for tr in soup.select("table tr"):
            tds = tr.find_all("td")
            if len(tds) < 3:
                continue
            dno = tds[0].get_text(strip=True)
            if not dno.isdigit() or dno in seen_dno:
                continue
            dt_txt = tds[1].get_text(" ", strip=True)
            m_dt = re.search(r"(\d{1,2})\s+([а-яА-ЯёЁ]+)\s+(\d{4})(?:\s+(\d{2}:\d{2}))?", dt_txt)
            if not m_dt:
                continue
            mon = MONTH_RU.get(m_dt.group(2).lower())
            if not mon:
                continue
            dt = f"{int(m_dt.group(3)):04d}-{mon:02d}-{int(m_dt.group(1)):02d}"
            if not valid_iso_date(dt):
                continue
            dtime = m_dt.group(4) or ""
            # Extract exact leaf ball spans (<span class="b ...">) to avoid double-counting wrapper spans
            ball_els = [el.get_text(strip=True) for el in tds[2].select("span.b") if el.get_text(strip=True).isdigit()]
            if not ball_els:
                ball_els = re.findall(r"\d+", tds[2].get_text(" ", strip=True))
            nums = [int(x) for x in ball_els]
            if len(nums) != k_main + k_bonus:
                continue
            seen_dno.add(dno)
            mains = nums[:k_main]
            bonuses = nums[k_main:] if k_bonus else None
            draws.append(
                make_draw_row(
                    gid, "RU", dt, sid,
                    seq=dno, draw_number=dno,
                    main_nums=mains, drawn_order=mains, bonus_nums=bonuses,
                    extra_label={"draw_time": dtime} if dtime else None,
                )
            )

    parse_lotoarh("ru/lotoarh_5x36.html", "ru_gosloto_5_36", f"{AGENT_SLUG}_ru_gosloto_5_36_lotoarh", 5, 1)
    parse_lotoarh("ru/lotoarh_4x20.html", "ru_gosloto_4_20", f"{AGENT_SLUG}_ru_gosloto_4_20_lotoarh", 4, 4)
    parse_lotoarh("ru/lotoarh_7x49.html", "ru_sportloto_7_49", f"{AGENT_SLUG}_ru_sportloto_7_49_lotoarh", 7, 0)
    return draws


def parse_ci_lonaci() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    p = RAW_DIR / "ci/lonaci_loto_bonheur_all_months.json"
    ci = json.loads(p.read_text(encoding="utf-8"))
    sid = f"{AGENT_SLUG}_ci_lonaci_api"
    seen_key: set[tuple[str, str, str]] = set()
    seq_by_date: dict[str, int] = defaultdict(int)

    for mblock in ci.get("months", []):
        my = str(mblock.get("monthYear", "")).strip().lower()
        parts = my.split()
        if len(parts) != 2 or not parts[1].isdigit():
            continue
        ref_mon = MONTH_FR.get(parts[0])
        ref_yr = int(parts[1])
        if not ref_mon:
            continue
        for week in mblock.get("drawsResultsWeekly", []) or []:
            for day in week.get("drawResultsDaily", []) or []:
                d_txt = str(day.get("date", "")).strip()
                m_dm = re.search(r"(\d{1,2})/(\d{1,2})", d_txt)
                if not m_dm:
                    continue
                dd, mm = int(m_dm.group(1)), int(m_dm.group(2))
                yy = ref_yr
                if ref_mon == 1 and mm == 12:
                    yy -= 1
                elif ref_mon == 12 and mm == 1:
                    yy += 1
                dt = f"{yy:04d}-{mm:02d}-{dd:02d}"
                if not valid_iso_date(dt):
                    continue
                dr = day.get("drawResults")
                if not isinstance(dr, dict):
                    continue
                for bucket in ("standardDraws", "nightDraws"):
                    for item in dr.get(bucket, []) or []:
                        wn = str(item.get("winningNumbers") or "")
                        nums = [int(x) for x in re.findall(r"\d+", wn)]
                        if len(nums) != 5 or len(set(nums)) != 5 or any(x < 1 or x > 90 for x in nums):
                            continue
                        dname = str(item.get("drawName") or "").strip()
                        key = (dt, dname, json_int_list(nums, sort=False))
                        if key in seen_key:
                            continue
                        seen_key.add(key)
                        seq_by_date[dt] += 1
                        mn = [int(x) for x in re.findall(r"\d+", str(item.get("machineNumbers") or ""))]
                        extra: dict[str, Any] = {"draw_name": dname, "bucket": bucket}
                        if len(mn) == 5:
                            extra["machine_numbers"] = mn
                        if item.get("entryHash"):
                            extra["entry_hash"] = item["entryHash"]
                        draws.append(
                            make_draw_row(
                                "ci_loto_bonheur_5_90", "CI", dt, sid,
                                seq=seq_by_date[dt],
                                draw_number=str(item.get("seqNo") or ""),
                                main_nums=nums, drawn_order=nums,
                                extra_label=extra,
                            )
                        )
    return draws


def parse_morocco_marocloto() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []
    p = RAW_DIR / "ma/marocloto_2022_2026.json"
    ma = json.loads(p.read_text(encoding="utf-8"))
    sid = f"{AGENT_SLUG}_ma_loto_marocloto"
    seen: set[str] = set()
    for d in ma.get("draws", []):
        dt = d["date"]
        if not valid_iso_date(dt) or dt in seen:
            continue
        mains = d.get("main", [])
        bon = d.get("bonus", [])
        if len(mains) != 6 or len(set(mains)) != 6 or any(x < 1 or x > 49 for x in mains):
            continue
        if len(bon) != 1 or bon[0] < 1 or bon[0] > 49 or bon[0] in mains:
            continue
        seen.add(dt)
        m_no = re.search(r"(\d+)$", d.get("label", ""))
        dno = m_no.group(1) if m_no else d.get("id", "")
        draws.append(
            make_draw_row(
                "ma_loto_6_49", "MA", dt, sid,
                draw_number=dno, main_nums=mains, bonus_nums=bon,
            )
        )
    return draws


def parse_lotteryguru_succeeded() -> list[dict[str, Any]]:
    draws: list[dict[str, Any]] = []

    def load_lg(key: str) -> tuple[str, list[dict[str, Any]]]:
        p = RAW_DIR / "lotteryguru" / f"{key}.json"
        if not p.exists():
            return "", []
        d = json.loads(p.read_text(encoding="utf-8"))
        return f"{AGENT_SLUG}_lg_{key}", d.get("entries", [])

    # 1. Mauritius Loto 6/40
    sid, ents = load_lg("mu_loto_6_40")
    seen_mu: set[str] = set()
    for e in ents:
        dt = parse_en_date(e["date_str"])
        if not dt or dt in seen_mu or not e["groups"]:
            continue
        nums = [int(b["val"]) for b in e["groups"][0] if b["val"].isdigit()]
        if len(nums) == 6 and len(set(nums)) == 6 and all(1 <= x <= 40 for x in nums):
            seen_mu.add(dt)
            draws.append(make_draw_row("mu_loto_6_40", "MU", dt, sid, main_nums=nums))

    # 2. Kazakhstan Loto 6/49 + 1 bonus
    sid, ents = load_lg("kz_loto_6_49")
    seen_kz: set[str] = set()
    for e in ents:
        dt = parse_en_date(e["date_str"])
        if not dt or dt in seen_kz or not e["groups"]:
            continue
        g = e["groups"][0]
        mains = [int(b["val"]) for b in g if not b["rev"] and b["val"].isdigit()]
        bons = [int(b["val"]) for b in g if b["rev"] and b["val"].isdigit()]
        if len(mains) == 6 and len(bons) == 1 and len(set(mains)) == 6 and bons[0] not in mains and all(1 <= x <= 49 for x in mains + bons):
            seen_kz.add(dt)
            draws.append(make_draw_row("kz_loto_6_49", "KZ", dt, sid, main_nums=mains, bonus_nums=bons))

    # 3. Kenya Daily Lotto (6/40, 0..39, up to 2 draws/day) & Mega Jackpot (6/40, 0..39)
    for key, gid in [("ke_lotto", "ke_lotto"), ("ke_lotto_mega_jackpot", "ke_lotto_mega_jackpot")]:
        sid, ents = load_lg(key)
        seen_ke: set[tuple[str, str]] = set()
        seq_ke: dict[str, int] = defaultdict(int)
        for e in ents:
            dt = parse_en_date(e["date_str"])
            if not dt:
                continue
            for grp in e.get("groups", []):
                nums = [int(b["val"]) for b in grp if b["val"].isdigit()]
                if len(nums) != 6 or len(set(nums)) != 6 or any(x < 0 or x > 39 for x in nums):
                    continue
                k = (dt, json_int_list(nums, sort=True))
                if k in seen_ke:
                    continue
                seen_ke.add(k)
                seq_ke[dt] += 1
                draws.append(make_draw_row(gid, "KE", dt, sid, seq=seq_ke[dt], main_nums=nums))

    # 4. Nigeria Baba Ijebu 5/90 (combine all 5 succeeded Baba Ijebu 5/90 games)
    ng_subgames = [
        ("ng_baba_bingo", "Bingo"),
        ("ng_baba_peoples", "Peoples"),
        ("ng_baba_fortune", "Fortune"),
        ("ng_baba_lucky", "Lucky"),
        ("ng_baba_midweek", "Midweek"),
    ]
    seen_ng: set[tuple[str, str]] = set()
    seq_ng: dict[str, int] = defaultdict(int)
    for key, label in ng_subgames:
        sid, ents = load_lg(key)
        for e in ents:
            dt = parse_en_date(e["date_str"])
            if not dt or not e.get("groups"):
                continue
            nums = [int(b["val"]) for b in e["groups"][0] if b["val"].isdigit()]
            if len(nums) != 5 or len(set(nums)) != 5 or any(x < 1 or x > 90 for x in nums):
                continue
            if (dt, label) in seen_ng:
                continue
            seen_ng.add((dt, label))
            seq_ng[dt] += 1
            draws.append(
                make_draw_row(
                    "ng_baba_ijebu_5_90", "NG", dt, sid,
                    seq=seq_ng[dt], main_nums=nums, drawn_order=nums,
                    extra_label={"subgame": label},
                )
            )

    return draws


def parse_lotterytexts_group() -> list[dict[str, Any]]:
    """Parse Malta Super 5, Malta Lotto 5/90, Cyprus Lotto 6/49, and Azerbaijan 6/40 from LotteryTexts."""
    draws: list[dict[str, Any]] = []
    specs = [
        ("mt/lotterytexts_mt_super_5.html", "mt_super_5", "MT", f"{AGENT_SLUG}_mt_super_5_lotterytexts", 5, 45, False),
        ("mt/lotterytexts_mt_lotto.html", "mt_lotto", "MT", f"{AGENT_SLUG}_mt_lotto_lotterytexts", 5, 90, True),
        ("cy/lotterytexts_cy_lotto.html", "cy_lotto", "CY", f"{AGENT_SLUG}_cy_lotto_lotterytexts", 6, 49, False),
        ("az/lotterytexts_az_6_40.html", "az_loto_6_40", "AZ", f"{AGENT_SLUG}_az_loto_6_40_lotterytexts", 6, 40, False),
    ]
    for rel, gid, iso2, sid, k, pool, preserve_order in specs:
        p = RAW_DIR / rel
        if not p.exists():
            continue
        soup = BeautifulSoup(p.read_text(encoding="utf-8", errors="ignore"), "html.parser")
        seen: set[str] = set()
        for tr in soup.select("table tr"):
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(tds) < 2:
                continue
            dt = parse_en_date(tds[0])
            if not dt or dt in seen:
                continue
            nums = [int(x) for x in re.findall(r"\d+", tds[1])]
            if len(nums) != k or len(set(nums)) != k or any(x < 1 or x > pool for x in nums):
                continue
            seen.add(dt)
            draws.append(
                make_draw_row(
                    gid, iso2, dt, sid,
                    main_nums=nums,
                    drawn_order=nums if preserve_order else None,
                )
            )
    return draws


def validate_against_regimes(draws_df: pd.DataFrame, all_regimes_df: pd.DataFrame) -> None:
    """Strictly verify 100% of draws match a regime and satisfy ball count/range/uniqueness rules."""
    reg_by_game = {gid: grp.sort_values("effective_from") for gid, grp in all_regimes_df.groupby("game_id")}
    errors: list[str] = []
    for i, row in draws_df.iterrows():
        gid = row["game_id"]
        dt = row["draw_date"]
        if not valid_iso_date(dt):
            errors.append(f"Invalid date {dt} for {gid}")
            continue
        if gid not in reg_by_game:
            errors.append(f"No regimes defined for {gid}")
            continue
        matched = None
        for _, r in reg_by_game[gid].iterrows():
            s = str(r["effective_from"]).strip() if pd.notna(r["effective_from"]) and str(r["effective_from"]).strip() else "0001-01-01"
            e = str(r["effective_to"]).strip() if pd.notna(r["effective_to"]) and str(r["effective_to"]).strip() else "9999-12-31"
            if s <= dt <= e:
                matched = r
                break
        if matched is None:
            errors.append(f"No matching regime for {gid} on {dt}")
            continue

        # Validate main numbers if matrix game (digits/passive can have repeated digits!)
        m_str = str(row["main_numbers"] or "").strip()
        b_str = str(row["bonus_numbers"] or "").strip()
        ts = matched.get("ticket_space_size")
        is_digits_or_passive = pd.notna(ts) and str(ts).strip() != "" and float(ts) > 0
        if m_str and not is_digits_or_passive:
            nums = json.loads(m_str)
            k = int(matched["main_pick_k"])
            mn = int(matched["main_min_val"])
            mx = int(matched["main_max_val"])
            if len(nums) != k or len(set(nums)) != k or min(nums) < mn or max(nums) > mx:
                errors.append(f"Main numbers {nums} violate {matched['regime_id']} ({k} of {mn}..{mx}) on {dt}")
        if b_str:
            bnums = json.loads(b_str)
            bm = int(matched["bonus_pick_m"])
            bmn = int(matched["bonus_min_val"])
            bmx = int(matched["bonus_max_val"])
            if len(bnums) != bm or len(set(bnums)) != bm or min(bnums) < bmn or max(bnums) > bmx:
                errors.append(f"Bonus numbers {bnums} violate {matched['regime_id']} ({bm} of {bmn}..{bmx}) on {dt}")
            if str(matched["bonus_from_same_pool"]).lower() == "true" and m_str:
                if set(json.loads(m_str)) & set(bnums):
                    errors.append(f"Same-pool overlap main={m_str} bonus={b_str} for {gid} on {dt}")
        if len(errors) >= 25:
            break

    if errors:
        raise RuntimeError("Regime validation failed:\n  " + "\n  ".join(errors))
    print(f"[PASS] 100% of {len(draws_df):,} draws validated against game_rule_regimes!")


def main() -> None:
    existing_dates = load_existing_wave1_dates()
    print(f"Loaded existing Wave 1 dates across {len(existing_dates)} games (read-only).")

    all_draws: list[dict[str, Any]] = []
    parsers = [
        ("Australia", lambda: parse_australia(existing_dates)),
        ("Thailand", lambda: parse_thailand(existing_dates)),
        ("Japan", parse_japan),
        ("Hong Kong", lambda: parse_hong_kong(existing_dates)),
        ("Philippines & Malaysia (Lottolyzer)", lambda: parse_lottolyzer_ph_and_my(existing_dates)),
        ("Philippines Digits Catchup (HF)", lambda: parse_ph_digits_catchup(existing_dates)),
        ("Malaysia 4D (4Dmoon + LG)", lambda: parse_malaysia_4d(existing_dates)),
        ("India Kerala", parse_india_kerala),
        ("South Africa", lambda: parse_south_africa(existing_dates)),
        ("Turkey Pre-2020", lambda: parse_turkey(existing_dates)),
        ("Russia Stoloto", parse_russia),
        ("Cote d'Ivoire LONACI", parse_ci_lonaci),
        ("Morocco MarocLoto", parse_morocco_marocloto),
        ("LotteryGuru (MU/KZ/KE/NG)", parse_lotteryguru_succeeded),
        ("LotteryTexts (MT/CY/AZ)", parse_lotterytexts_group),
    ]
    for label, fn in parsers:
        part = fn()
        print(f"  {label:38s}: +{len(part):7,d} draws")
        all_draws.extend(part)

    draws_df = pd.DataFrame(all_draws)
    before = len(draws_df)
    draws_df = draws_df.drop_duplicates(subset=["draw_id"], keep="first")
    draws_df = draws_df.drop_duplicates(
        subset=["game_id", "draw_date", "draw_number", "main_numbers", "bonus_numbers", "ticket_number_str", "extra_label"],
        keep="first",
    )
    draws_df = draws_df.sort_values(["game_id", "draw_date", "draw_id"]).reset_index(drop=True)
    print(f"\nDeduplicated draws: {before:,} -> {len(draws_df):,} across {draws_df['game_id'].nunique()} games.")

    # Build new games & regimes tables
    new_games, new_regimes = build_new_games_and_regimes()
    existing_regimes_df = pd.read_csv(DATA_CURATED / "game_rule_regimes.csv", dtype=str, keep_default_na=False)
    combined_regimes_df = pd.concat([existing_regimes_df, pd.DataFrame(new_regimes)], ignore_index=True)

    # Validate 100% of draws against combined Wave 1 + Wave 2 regimes!
    validate_against_regimes(draws_df, combined_regimes_df)

    # Build sources_manifest from all raw manifests, counting exact records emitted per source_id!
    counts_by_sid = draws_df["source_id"].value_counts().to_dict()
    raw_manifests = []
    for mfn in ["direct_manifest.json", "lottolyzer_manifest.json", "lotteryguru_manifest.json", "official_alt_manifest.json"]:
        mp = RAW_DIR / mfn
        if mp.exists():
            raw_manifests.extend(json.loads(mp.read_text(encoding="utf-8")))

    manifest_rows: list[dict[str, Any]] = []
    seen_sids: set[str] = set()
    for item in raw_manifests:
        sid = item.get("source_id", "")
        if not sid or sid in seen_sids or item.get("status") != "ok":
            continue
        # Only register sources that actually contributed records
        rec_cnt = int(counts_by_sid.get(sid, 0))
        if rec_cnt == 0:
            continue
        seen_sids.add(sid)
        lp = REPO_ROOT / item["local_path"] if item.get("local_path") else None
        manifest_rows.append(
            build_source_entry(
                source_id=sid,
                agent_slug=AGENT_SLUG,
                title=item.get("title", sid),
                url=item.get("url", ""),
                local_path=lp,
                license_or_terms=item.get("license_or_terms", "Official Public Draw Results (Facts)"),
                zenodo_tier=item.get("zenodo_tier", "public_facts_only"),
                record_count=rec_cnt,
                notes=item.get("notes", ""),
            )
        )

    # Check every draw source_id is registered in manifest
    missing_sids = set(draws_df["source_id"].unique()) - {m["source_id"] for m in manifest_rows}
    if missing_sids:
        raise RuntimeError(f"Unregistered source_ids in draws: {missing_sids}")

    # Write staged tables
    p_draws = write_staged_table(AGENT_SLUG, "draws", draws_df, as_parquet=True)
    p_games = write_staged_table(AGENT_SLUG, "games", new_games, as_parquet=False)
    p_reg = write_staged_table(AGENT_SLUG, "game_rule_regimes", new_regimes, as_parquet=False)
    p_src = write_staged_table(AGENT_SLUG, "sources_manifest", manifest_rows, as_parquet=False)

    print(f"\nWrote staged tables:")
    print(f"  {p_draws} ({len(draws_df):,} rows)")
    print(f"  {p_games} ({len(new_games)} new games)")
    print(f"  {p_reg} ({len(new_regimes)} new regimes)")
    print(f"  {p_src} ({len(manifest_rows)} sources)")


if __name__ == "__main__":
    main()
