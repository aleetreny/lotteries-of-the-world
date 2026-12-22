#!/usr/bin/env python3
"""Canonical European games catalogue (44 games) and exact historical game_rule_regimes."""

from __future__ import annotations

from math import comb
from typing import Any


def _keno_top_odds(pool_n: int, drawn_d: int, pick_p: int) -> int:
    """Exact 1-in-X odds of matching all pick_p numbers when drawn_d are drawn from pool_n."""
    return round(comb(pool_n, pick_p) / comb(drawn_d, pick_p))


def build_games() -> list[dict[str, Any]]:
    """Return canonical catalogue of 44 major Spanish, pan-European, and national European games."""
    return [
        # =====================================================================
        # SPAIN (SELAE)
        # =====================================================================
        {
            "game_id": "es_el_gordo_navidad",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "El Gordo de Navidad (Spanish Christmas Lottery)",
            "native_name": "Sorteo Extraordinario de Navidad",
            "is_national_flagship": True,
            "mechanic_family": "passive_raffle_ticket",
            "draw_mechanism": "golden_drum_bombos",
            "launch_year": 1812,
            "end_year": None,
            "status": "active",
            "draw_frequency": "annual",
            "current_main_pick_k": None,
            "current_main_pool_n": None,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 100000,
            "jackpot_odds_denominator": 100000,
            "ticket_price_local": 20.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 21.6,
            "nominal_rtp_pct": 70.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 4000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 4320000.0,
            "record_jackpot_date": "2011-12-22",
            "annual_prize_pool_usd": 2920000000.0,
            "tradition_and_context": (
                "World's largest annual lottery prize pool (~EUR 2.7B) held every December 22 since 1812 "
                "(Cadiz, during the Peninsular War) without a single interruption—even two parallel draws "
                "occurred in 1938 during the Spanish Civil War. Uses two iconic brass bombos (one holding "
                "100,000 wooden boxwood balls 00000-99999, the other 1,807 prize balls) sung aloud by "
                "pupils of Colegio de San Ildefonso in Madrid. Ticket space expanded from 66,000 (1970-2004) "
                "to 85,000 (2005-2010) to 100,000 (2011-present). Standard entry is a decimo (EUR 20, "
                "1/10 of a EUR 200 billete; EUR 400,000 top prize per decimo)."
            ),
            "source_urls": (
                "https://es.wikipedia.org/wiki/Anexo:Sorteo_Extraordinario_de_Navidad|"
                "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_de_Navidad|"
                "https://www.loteriasyapuestas.es"
            ),
        },
        {
            "game_id": "es_el_nino",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "El Nino (Epiphany Extraordinary Lottery)",
            "native_name": "Sorteo Extraordinario del Nino",
            "is_national_flagship": True,
            "mechanic_family": "passive_raffle_ticket",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1908,
            "end_year": None,
            "status": "active",
            "draw_frequency": "annual",
            "current_main_pick_k": None,
            "current_main_pool_n": None,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 100000,
            "jackpot_odds_denominator": 100000,
            "ticket_price_local": 20.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 21.6,
            "nominal_rtp_pct": 70.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 2000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 2160000.0,
            "record_jackpot_date": "2026-01-06",
            "annual_prize_pool_usd": 830000000.0,
            "tradition_and_context": (
                "Spain's second-largest annual lottery draw, celebrated on Epiphany (January 6 since 1999; "
                "January 5 previously). Informal records date back to 1908 and the draw was formally "
                "institutionalized as Sorteo Extraordinario del Nino in 1941. Uses the modern 5-drum "
                "multi-bombo system (one drum per digit 0-9) distributing EUR 770M+ across 100,000 numbers "
                "(EUR 2M per serie / EUR 200,000 per decimo) with generous 37.8% ticket hit rate via 3 reintegros."
            ),
            "source_urls": (
                "https://www.decimosdeloterias.es/loteria-del-nino/estadisticas/|"
                "https://es.wikipedia.org/wiki/Sorteo_Extraordinario_del_Ni%C3%B1o"
            ),
        },
        {
            "game_id": "es_la_primitiva",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "La Primitiva",
            "native_name": "La Primitiva",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1985,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6) * 10,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 101724559.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 115000000.0,
            "record_jackpot_date": "2015-10-15",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Modern revival (17 October 1985) of King Charles III's 1763 Real Loteria Primitiva. "
                "Draws 6/49 plus 1 Complementario from the same drum; Reintegro (0-9, separate drum) "
                "was added 20 June 1991, and Categoria Especial (6 + Reintegro, 1-in-139,838,160) became "
                "the top jackpot tier in November 2012. Expanded to Monday/Thursday/Saturday in July 2022."
            ),
            "source_urls": "https://www.lotoideas.com/primitiva-resultados-historicos-de-todos-los-sorteos/|https://www.loteriasyapuestas.es",
        },
        {
            "game_id": "es_bonoloto",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "BonoLoto",
            "native_name": "BonoLoto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1988,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6),
            "ticket_price_local": 0.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 0.54,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 10614853.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 11500000.0,
            "record_jackpot_date": "2023-12-11",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "High-frequency low-cost Spanish 6/49 lotto launched 28 February 1988 (EUR 0.50/bet). "
                "Draws 6/49 + 1 Complementario from same drum + Reintegro (0-9) added June 1991. "
                "Expanded to 7 days/week in March 2022, yielding ~9,500 historical draws."
            ),
            "source_urls": "https://www.lotoideas.com/bonoloto-resultados-historicos-de-todos-los-sorteos/|https://www.loteriasyapuestas.es",
        },
        {
            "game_id": "es_el_gordo_primitiva",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "El Gordo de la Primitiva",
            "native_name": "El Gordo de la Primitiva",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1993,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 54,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(54, 5) * 10,
            "ticket_price_local": 1.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.62,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 33024545.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 45000000.0,
            "record_jackpot_date": "2011-08-07",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Sunday weekly Spanish jackpot game launched October 1993 (originally 6/49 monthly/weekly) "
                "and reformatted on 6 February 2005 to 5/54 + 1 Numero Clave (0-9) with guaranteed EUR 5M "
                "minimum jackpot. Staged archive covers the entire modern 5/54+1/10 regime (2005-2026)."
            ),
            "source_urls": "https://www.lotoideas.com/el-gordo-de-la-primitiva-resultados-historicos-de-todos-los-sorteos/",
        },
        {
            "game_id": "es_lototurf",
            "operator_id": "es_selae",
            "iso2": "ES",
            "game_name": "Lototurf",
            "native_name": "Lototurf",
            "is_national_flagship": False,
            "mechanic_family": "hybrid",
            "draw_mechanism": "mixed_historical",
            "launch_year": 2005,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 31,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 12,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(31, 6) * 12,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Hybrid Spanish lotto + horse racing game launched 23 October 2005: pick 6/31 drawn by "
                "mechanical balls plus the winning horse (1-12) of the designated 4th race; Reintegro (0-9) "
                "recorded in archive from January 2018."
            ),
            "source_urls": "https://www.lotoideas.com/lototurf-resultados-historicos-de-todos-los-sorteos/",
        },
        # =====================================================================
        # PAN-EUROPEAN SUPRANATIONAL (INTL)
        # =====================================================================
        {
            "game_id": "eu_euromillions",
            "operator_id": "eu_euromillions",
            "iso2": "INTL",
            "game_name": "EuroMillions",
            "native_name": "EuroMillions / Euromillones",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 2004,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 50,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 12,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(50, 5) * comb(12, 2),
            "ticket_price_local": 2.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.7,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 250000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 270000000.0,
            "record_jackpot_date": "2025-03-28",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Transnational European lottery launched 13 February 2004 by France (FDJ), Spain (SELAE), "
                "and UK (Camelot), joined in October 2004 by Austria, Belgium, Ireland, Luxembourg, Portugal, "
                "and Switzerland (9 countries). Drawn in Paris via two Stresa/Paquerette machines across "
                "3 exact star-pool regimes: 2/9 (2004-2011), 2/11 (2011-2016), and 2/12 (2016-present)."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/euromillions-my-million/historique",
        },
        {
            "game_id": "eu_eurojackpot",
            "operator_id": "eu_eurojackpot",
            "iso2": "INTL",
            "game_name": "Eurojackpot",
            "native_name": "Eurojackpot",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 2012,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 50,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 12,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(50, 5) * comb(12, 2),
            "ticket_price_local": 2.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.16,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 120000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 130000000.0,
            "record_jackpot_date": "2022-07-22",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Pan-European lottery consortium across 19 Central, Northern, and Southern European countries "
                "(Germany, Finland, Denmark, Netherlands, Italy, Spain/ONCE, Poland, Hungary, Czechia, Sweden, "
                "Norway, Greece, etc.). Launched 23 March 2012; drawn in Helsinki using Venus machines across "
                "3 exact Euro-number regimes: 2/8 (2012-2014), 2/10 (2014-2022), 2/12 + Tue/Fri draws (2022-present)."
            ),
            "source_urls": "https://github.com/dev-baris/lottery-archive|https://bet.szerencsejatek.hu/cmsfiles/eurojackpot.csv",
        },
        {
            "game_id": "eu_eurodreams",
            "operator_id": "eu_euromillions",
            "iso2": "INTL",
            "game_name": "EuroDreams",
            "native_name": "EuroDreams",
            "is_national_flagship": False,
            "mechanic_family": "annuity_matrix",
            "draw_mechanism": "digital_rng",
            "launch_year": 2023,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 40,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 5,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(40, 6) * 5,
            "ticket_price_local": 2.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.7,
            "nominal_rtp_pct": 52.0,
            "jackpot_structure": "guaranteed_annuity",
            "record_jackpot_local": 7200000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 7776000.0,
            "record_jackpot_date": "2023-11-06",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Pan-European annuity lottery launched 6 November 2023 across 8 EuroMillions countries "
                "(FR, ES, IE, PT, BE, AT, CH, LU). Top prize pays EUR 20,000/month for 30 years (EUR 7.2M total). "
                "Notably uses a certified digital RNG draw mechanism rather than physical air-mix drums."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/eurodreams/historique",
        },
        {
            "game_id": "eu_vikinglotto",
            "operator_id": "eu_vikinglotto",
            "iso2": "INTL",
            "game_name": "Vikinglotto",
            "native_name": "Vikinglotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1993,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 48,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 5,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(48, 6) * 5,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 35000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 38000000.0,
            "record_jackpot_date": "2018-11-14",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Europe's first modern transnational lottery, launched 17 March 1993 by the five Nordic "
                "countries (NO, SE, DK, FI, IS) and later joined by EE, LV, LT, SI, and BE. Drawn Wednesdays "
                "at Norsk Tipping in Hamar, Norway. Transitioned from pure 6/48 (+3/+2 bonus) to 6/48 + 1/8 "
                "Viking number on 24 May 2017, then 6/48 + 1/5 Viking number on 9 June 2021."
            ),
            "source_urls": "https://www.veikkaus.fi/api/draw-results/v1/games/VIKING/draws/by-week/1993-W11",
        },
        # =====================================================================
        # FRANCE (FDJ)
        # =====================================================================
        {
            "game_id": "fr_loto",
            "operator_id": "fr_fdj",
            "iso2": "FR",
            "game_name": "FDJ Loto",
            "native_name": "Loto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1976,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 5) * 10,
            "ticket_price_local": 2.2,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.38,
            "nominal_rtp_pct": 53.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 30000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 33000000.0,
            "record_jackpot_date": "2021-12-04",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "France's iconic national draw game launched 19 May 1976 by La Francaise des Jeux (FDJ). "
                "Ran for 32 years as 6/49 + 1 boule complementaire (often with two consecutive draws per day, "
                "1er & 2eme tirage) until 4 October 2008; reformatted on 6 October 2008 as Nouveau Loto "
                "(5/49 + 1/10 Numero Chance) with Monday/Wednesday/Saturday draws."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/loto/historique",
        },
        {
            "game_id": "fr_super_loto",
            "operator_id": "fr_fdj",
            "iso2": "FR",
            "game_name": "FDJ Super Loto & Grand Loto",
            "native_name": "Super Loto / Grand Loto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1996,
            "end_year": None,
            "status": "active",
            "draw_frequency": "special_events",
            "current_main_pick_k": 5,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 5) * 10,
            "ticket_price_local": 3.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 3.24,
            "nominal_rtp_pct": 53.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 21000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 22680000.0,
            "record_jackpot_date": "2026-11-13",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Special event French Loto draws held on Friday the 13th, Bastille Day, Heritage Days "
                "(Loto du Patrimoine), and Christmas (Grand Loto de Noel) since May 1996, featuring boosted "
                "guaranteed jackpots (EUR 13M-20M+)."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/loto/historique",
        },
        {
            "game_id": "fr_keno",
            "operator_id": "fr_fdj",
            "iso2": "FR",
            "game_name": "FDJ Keno",
            "native_name": "Keno (Gagnant a Vie)",
            "is_national_flagship": False,
            "mechanic_family": "keno_style",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1993,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 16,
            "current_main_pool_n": 56,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": _keno_top_odds(56, 16, 10),
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 62.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 2000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 2160000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "High-frequency FDJ draw game launched 16 September 1993. Ran 20/70 twice daily (midi & soir) "
                "for 32 years (>19,100 draws) through 2 November 2025, before switching to 16/56 once daily "
                "on 3 November 2025."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/keno/historique",
        },
        {
            "game_id": "fr_crescendo",
            "operator_id": "fr_fdj",
            "iso2": "FR",
            "game_name": "FDJ Crescendo",
            "native_name": "Crescendo",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "digital_rng",
            "launch_year": 2025,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 10,
            "current_main_pool_n": 25,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(25, 10),
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 60.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 700000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 756000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "FDJ Saturday hourly escalating-jackpot draw game launched 8 November 2025: 7 consecutive "
                "Saturday draws (13:00-19:00), drawing 10/25 plus a letter (A-Z)."
            ),
            "source_urls": "https://www.fdj.fr/jeux-de-tirage/crescendo/historique",
        },
        # =====================================================================
        # UNITED KINGDOM (National Lottery)
        # =====================================================================
        {
            "game_id": "gb_lotto",
            "operator_id": "gb_national_lottery",
            "iso2": "GB",
            "game_name": "UK National Lottery Lotto",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1994,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 59,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 59,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(59, 6),
            "ticket_price_local": 2.0,
            "ticket_price_currency": "GBP",
            "ticket_price_usd": 2.54,
            "nominal_rtp_pct": 53.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 66070646.0,
            "record_jackpot_currency": "GBP",
            "record_jackpot_usd": 96000000.0,
            "record_jackpot_date": "2016-01-09",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Launched 19 November 1994 with Arthurian-named machines (Guinevere, Arthur, Lancelot, "
                "Merlin). Famous textbook matrix expansion on 10 October 2015 from 6/49+1 bonus (1-in-13.98M) "
                "to 6/59+1 bonus (1-in-45.06M). Complete archive includes draw order, machine, ball set, "
                "jackpot, and winners from Draw #1."
            ),
            "source_urls": "http://lottery.merseyworld.com/|https://www.national-lottery.co.uk/results/lotto/draw-history",
        },
        {
            "game_id": "gb_thunderball",
            "operator_id": "gb_national_lottery",
            "iso2": "GB",
            "game_name": "UK National Lottery Thunderball",
            "native_name": "Thunderball",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1999,
            "end_year": None,
            "status": "active",
            "draw_frequency": "four_times_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 39,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 14,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(39, 5) * 14,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "GBP",
            "ticket_price_usd": 1.27,
            "nominal_rtp_pct": 52.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 500000.0,
            "record_jackpot_currency": "GBP",
            "record_jackpot_usd": 635000.0,
            "record_jackpot_date": "2010-05-12",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Fixed-top-prize UK National Lottery game launched 12 June 1999 as 5/34 + 1/14 (GBP 250,000 "
                "top prize), expanded on 12 May 2010 to 5/39 + 1/14 with GBP 500,000 unshared top prize."
            ),
            "source_urls": "https://www.lottery.co.uk/thunderball/results/archive-1999|https://www.national-lottery.co.uk/results/thunderball/draw-history",
        },
        {
            "game_id": "gb_set_for_life",
            "operator_id": "gb_national_lottery",
            "iso2": "GB",
            "game_name": "UK National Lottery Set For Life",
            "native_name": "Set For Life",
            "is_national_flagship": False,
            "mechanic_family": "annuity_matrix",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 2019,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 47,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(47, 5) * 10,
            "ticket_price_local": 1.5,
            "ticket_price_currency": "GBP",
            "ticket_price_usd": 1.9,
            "nominal_rtp_pct": 51.0,
            "jackpot_structure": "guaranteed_annuity",
            "record_jackpot_local": 3600000.0,
            "record_jackpot_currency": "GBP",
            "record_jackpot_usd": 4570000.0,
            "record_jackpot_date": "2019-03-18",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "UK annuity draw game launched 18 March 2019 paying GBP 10,000/month for 30 years (GBP 3.6M). "
                "Note: 4 archive years (2019, 2020, 2022, 2023) cleanly archived; remaining years gated by "
                "source anti-bot challenge and omitted rather than bypassed."
            ),
            "source_urls": "https://www.lottery.co.uk/set-for-life/results/archive-2019|https://www.national-lottery.co.uk/results/set-for-life/draw-history",
        },
        # =====================================================================
        # IRELAND
        # =====================================================================
        {
            "game_id": "ie_lotto",
            "operator_id": "ie_national_lottery",
            "iso2": "IE",
            "game_name": "Irish Lotto",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1988,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 47,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 47,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(47, 6),
            "ticket_price_local": 2.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.16,
            "nominal_rtp_pct": 54.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 19060800.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 21700000.0,
            "record_jackpot_date": "2022-01-15",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Iconic case study in gradual matrix expansion across FIVE distinct regimes since 16 April 1988: "
                "6/36 (1988-1992, famously targeted by Stefan Klincewicz's 1992 syndicate buying 80% of all "
                "1.95M combinations!), 6/39+1 (1992-1994), 6/42+1 (1994-2006), 6/45+1 (2006-2015), and "
                "6/47+1 (2015-present). Archive captures 31 clean years (1988-2016, 2018-2019 = 3,110 draws) "
                "spanning all 5 regimes; 2017 & 2020-2026 omitted due to source anti-bot gate."
            ),
            "source_urls": "https://www.irishlottery.com/archive-1988|https://www.lottery.ie",
        },
        # =====================================================================
        # GERMANY (DLTB)
        # =====================================================================
        {
            "game_id": "de_lotto_6aus49",
            "operator_id": "de_dltb",
            "iso2": "DE",
            "game_name": "German Lotto 6aus49",
            "native_name": "LOTTO 6aus49",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1955,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 10,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6) * 10,
            "ticket_price_local": 1.2,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.3,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "capped_rollover",
            "record_jackpot_local": 48580715.3,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 52500000.0,
            "record_jackpot_date": "2024-01-03",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Germany's national flagship lottery run jointly by the 16 state lottery companies (DLTB). "
                "Inaugural draw held 9 October 1955 in Hamburg (first drawn ball: 13). Superzahl (0-9) "
                "was added for the top jackpot tier on 7 December 1991 (multiplying odds 10x from 13.98M "
                "to 139.84M); Zusatzzahl retired in May 2013. Complete 71-year history (>5,070 draws)."
            ),
            "source_urls": "https://github.com/daowa89/lottery-archive|https://www.lotto.de",
        },
        # =====================================================================
        # ITALY (ADM / Brightstar & Sisal)
        # =====================================================================
        {
            "game_id": "it_lotto_ruote",
            "operator_id": "it_adm_lotto",
            "iso2": "IT",
            "game_name": "Italian Gioco del Lotto (11 Ruote)",
            "native_name": "Il Gioco del Lotto",
            "is_national_flagship": True,
            "mechanic_family": "regional_wheels",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1863,
            "end_year": None,
            "status": "active",
            "draw_frequency": "four_times_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 90,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(90, 5),
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 53.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 6000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 6480000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Direct descendant of the 16th-century Genoese 'Gioco del Seminario' (5/90), unified as "
                "Italy's state Lotto in 1863. Official Brightstar/IGT archive provides 77,704 wheel draws "
                "(1939-2026) in exact drawn order across the 10 historic city wheels (Bari, Cagliari, Firenze, "
                "Genova, Milano, Napoli, Palermo, Roma, Torino, Venezia) plus Ruota Nazionale (RN) added "
                "4 May 2005. Famous for the 2003-2005 '53 on Venice' ritardatario mania (182 consecutive misses) "
                "and the 1995-1999 Milan blindfolded-boy rigging scandal that prompted automated air-mix Venus machines."
            ),
            "source_urls": "https://www.brightstarlottery.it/STORICO_ESTRAZIONI_LOTTO/storico.zip|https://www.lotto-italia.it",
        },
        {
            "game_id": "it_superenalotto",
            "operator_id": "it_sisal",
            "iso2": "IT",
            "game_name": "SuperEnalotto",
            "native_name": "SuperEnalotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1997,
            "end_year": None,
            "status": "active",
            "draw_frequency": "four_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 90,
            "current_bonus_pick_m": 2,
            "current_bonus_pool_b": 90,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(90, 6),
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 60.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 371133424.51,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 397000000.0,
            "record_jackpot_date": "2023-02-16",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "World's hardest major national lottery matrix: 6/90 = 1-in-622,614,630 jackpot odds, "
                "producing multi-year uncapped rollovers (record EUR 371.1M won 16 Feb 2023 by a 90-share "
                "system). Launched 3 December 1997 by Sisal; initially derived from the first drawn numbers "
                "of 6 Italian Lotto wheels until 1 July 2009 when dedicated SuperEnalotto machines took over. "
                "SuperStar (1-90 separate drum) added 28 March 2006."
            ),
            "source_urls": "https://github.com/federicodiluca/la-scimmia-vince|https://www.superenalotto.it",
        },
        # =====================================================================
        # AUSTRIA & SWITZERLAND
        # =====================================================================
        {
            "game_id": "at_lotto_6aus45",
            "operator_id": "at_lotterien",
            "iso2": "AT",
            "game_name": "Austrian Lotto 6aus45",
            "native_name": "Lotto 6 aus 45",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1986,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 45,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(45, 6),
            "ticket_price_local": 1.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.62,
            "nominal_rtp_pct": 48.8,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 14926157.3,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 17000000.0,
            "record_jackpot_date": "2018-11-21",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Austria's flagship lottery launched 7 September 1986 by Osterreichische Lotterien. "
                "Remarkably stable 6/45 + 1 Zusatzzahl (same drum) matrix unchanged for 40 continuous years "
                "(>3,715 draws), ideal as a long-horizon single-regime uniformity benchmark."
            ),
            "source_urls": "https://github.com/daowa89/lottery-archive|https://www.win2day.at",
        },
        {
            "game_id": "ch_swiss_lotto",
            "operator_id": "ch_swisslos",
            "iso2": "CH",
            "game_name": "Swiss Lotto",
            "native_name": "Swiss Lotto / Schweizer Zahlenlotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1970,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 42,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 6,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(42, 6) * 6,
            "ticket_price_local": 2.5,
            "ticket_price_currency": "CHF",
            "ticket_price_usd": 2.8,
            "nominal_rtp_pct": 53.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 70070000.0,
            "record_jackpot_currency": "CHF",
            "record_jackpot_usd": 79000000.0,
            "record_jackpot_date": "2024-03-02",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Switzerland's national lottery jointly run by Swisslos (German/Italian cantons) and "
                "Loterie Romande (French cantons) since 10 January 1970. Classic 4-regime progression: "
                "6/40+1 (1970-1979), 6/42+1 (1979-1986), 6/45+1 (1986-2013), and 6/42 + 1/6 Gluckszahl "
                "(2013-present). Archive captures 3,329 draws from 1970-01-10 to 2016-11-30 across all 4 regimes."
            ),
            "source_urls": "https://github.com/damoiser/swisslos|https://www.swisslos.ch",
        },
        # =====================================================================
        # POLAND (Totalizator Sportowy)
        # =====================================================================
        {
            "game_id": "pl_lotto",
            "operator_id": "pl_totalizator",
            "iso2": "PL",
            "game_name": "Polish Lotto 6/49",
            "native_name": "Lotto (formerly Duzy Lotek)",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1957,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6),
            "ticket_price_local": 3.0,
            "ticket_price_currency": "PLN",
            "ticket_price_usd": 0.75,
            "nominal_rtp_pct": 51.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 36726210.2,
            "record_jackpot_currency": "PLN",
            "record_jackpot_usd": 9800000.0,
            "record_jackpot_date": "2017-03-16",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "One of Europe's longest uninterrupted single-regime 6/49 lotteries: launched 27 January 1957 "
                "by state-owned Totalizator Sportowy as Toto-Lotek / Duzy Lotek (>7,440 consecutive 6/49 draws "
                "over 70 years with ZERO matrix changes)."
            ),
            "source_urls": "http://www.mbnet.com.pl/dl.txt|https://www.lotto.pl",
        },
        {
            "game_id": "pl_mini_lotto",
            "operator_id": "pl_totalizator",
            "iso2": "PL",
            "game_name": "Polish Mini Lotto 5/42",
            "native_name": "Mini Lotto (formerly Express Lotek)",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1976,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 5,
            "current_main_pool_n": 42,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(42, 5),
            "ticket_price_local": 2.0,
            "ticket_price_currency": "PLN",
            "ticket_price_usd": 0.5,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 556000.0,
            "record_jackpot_currency": "PLN",
            "record_jackpot_usd": 140000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Daily Polish 5-ball lottery launched 31 March 1976 as Express Lotek (5/49 from 1976-1978, "
                "reformatted to 5/42 on 3 January 1979; 50 years, 7,540 draws)."
            ),
            "source_urls": "http://www.mbnet.com.pl/el.txt|https://www.lotto.pl",
        },
        {
            "game_id": "pl_multi_multi",
            "operator_id": "pl_totalizator",
            "iso2": "PL",
            "game_name": "Polish Multi Multi 20/80",
            "native_name": "Multi Multi (formerly Multi Lotek)",
            "is_national_flagship": False,
            "mechanic_family": "keno_style",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1996,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_daily",
            "current_main_pick_k": 20,
            "current_main_pool_n": 80,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": _keno_top_odds(80, 20, 10),
            "ticket_price_local": 2.5,
            "ticket_price_currency": "PLN",
            "ticket_price_usd": 0.62,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 2500000.0,
            "record_jackpot_currency": "PLN",
            "record_jackpot_usd": 625000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Poland's twice-daily 20/80 Keno-style game launched 18 March 1996 (>17,220 draws)."
            ),
            "source_urls": "http://www.mbnet.com.pl/ml.txt|https://www.lotto.pl",
        },
        # =====================================================================
        # HUNGARY (Szerencsejatek Zrt.)
        # =====================================================================
        {
            "game_id": "hu_otoslotto",
            "operator_id": "hu_szerencsejatek",
            "iso2": "HU",
            "game_name": "Hungarian Otoslotto 5/90",
            "native_name": "Otoslotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1957,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 90,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(90, 5),
            "ticket_price_local": 400.0,
            "ticket_price_currency": "HUF",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 48.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 6613905020.0,
            "record_jackpot_currency": "HUF",
            "record_jackpot_usd": 17900000.0,
            "record_jackpot_date": "2024-10-19",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Hungary's national flagship 5/90 lottery launched 7 March 1957 (Week 10, 1957). "
                "Szerencsejatek Zrt. publishes the entire 70-year draw & prize CSV openly (3,642 draws, "
                "zero matrix changes since 1957)."
            ),
            "source_urls": "https://bet.szerencsejatek.hu/cmsfiles/otos.csv|https://www.szerencsejatek.hu",
        },
        {
            "game_id": "hu_hatoslotto",
            "operator_id": "hu_szerencsejatek",
            "iso2": "HU",
            "game_name": "Hungarian Hatoslotto 6/45",
            "native_name": "Hatoslotto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1988,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(45, 6),
            "ticket_price_local": 400.0,
            "ticket_price_currency": "HUF",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 48.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 3172971165.0,
            "record_jackpot_currency": "HUF",
            "record_jackpot_usd": 8600000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Hungarian 6/45 lottery launched October 1988. Featured a 7th supplementary ball (potszam, "
                "same drum) through 22 July 2007, then pure 6/45 from 29 July 2007 onward."
            ),
            "source_urls": "https://bet.szerencsejatek.hu/cmsfiles/hatos.csv",
        },
        {
            "game_id": "hu_skandinav_lotto",
            "operator_id": "hu_szerencsejatek",
            "iso2": "HU",
            "game_name": "Hungarian Skandinav Lotto 7/35",
            "native_name": "Skandinav lotto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mixed_historical",
            "launch_year": 1999,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 7,
            "current_main_pool_n": 35,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(35, 7),
            "ticket_price_local": 400.0,
            "ticket_price_currency": "HUF",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 48.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "HUF",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Unique Hungarian double-draw 7/35 lottery launched October 1999: every Wednesday features "
                "TWO separate 7/35 draws—a mechanical drum draw (gepi huzas, seq=1) and a manual hand-picked "
                "draw (kezi huzas, seq=2)—providing a rare natural experiment comparing mechanical vs manual draws!"
            ),
            "source_urls": "https://bet.szerencsejatek.hu/cmsfiles/skandi.csv",
        },
        {
            "game_id": "hu_keno",
            "operator_id": "hu_szerencsejatek",
            "iso2": "HU",
            "game_name": "Hungarian Keno 20/80",
            "native_name": "Keno",
            "is_national_flagship": False,
            "mechanic_family": "keno_style",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1996,
            "end_year": None,
            "status": "active",
            "draw_frequency": "daily",
            "current_main_pick_k": 20,
            "current_main_pool_n": 80,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": _keno_top_odds(80, 20, 10),
            "ticket_price_local": 300.0,
            "ticket_price_currency": "HUF",
            "ticket_price_usd": 0.81,
            "nominal_rtp_pct": 60.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": None,
            "record_jackpot_currency": "HUF",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Official daily Hungarian 20/80 Keno archive published directly by Szerencsejatek Zrt. "
                "(10,593 draws from March 1996 to December 2026)."
            ),
            "source_urls": "https://bet.szerencsejatek.hu/cmsfiles/keno.csv",
        },
        {
            "game_id": "hu_joker",
            "operator_id": "hu_szerencsejatek",
            "iso2": "HU",
            "game_name": "Hungarian Joker",
            "native_name": "Joker",
            "is_national_flagship": False,
            "mechanic_family": "digits_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1995,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": None,
            "current_main_pool_n": None,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 1000000,
            "jackpot_odds_denominator": 1000000,
            "ticket_price_local": 400.0,
            "ticket_price_currency": "HUF",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": None,
            "record_jackpot_currency": "HUF",
            "record_jackpot_usd": None,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Weekly 6-digit ordered add-on draw (000000-999999) published officially by Szerencsejatek "
                "Zrt. since Week 1 of 1995 (1,668 draws)."
            ),
            "source_urls": "https://bet.szerencsejatek.hu/cmsfiles/joker.csv",
        },
        # =====================================================================
        # NORDICS (Norway & Finland with full API draws)
        # =====================================================================
        {
            "game_id": "no_lotto",
            "operator_id": "no_norsk_tipping",
            "iso2": "NO",
            "game_name": "Norwegian Lotto 7/34",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1986,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 7,
            "current_main_pool_n": 34,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 34,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(34, 7),
            "ticket_price_local": 5.0,
            "ticket_price_currency": "NOK",
            "ticket_price_usd": 0.46,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 56000000.0,
            "record_jackpot_currency": "NOK",
            "record_jackpot_usd": 5200000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Norway's Saturday national institution operated by state-owned Norsk Tipping AS since "
                "19 April 1986 (7/34). Reduced supplementary tilleggstall from 3 to 1 on 21 March 2015. "
                "Official Norsk Tipping JSON API populates winning numbers from 27 August 2011 onward (792 draws)."
            ),
            "source_urls": "https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/lotto|https://www.norsk-tipping.no",
        },
        {
            "game_id": "fi_lotto",
            "operator_id": "fi_veikkaus",
            "iso2": "FI",
            "game_name": "Finnish Lotto",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1971,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 7,
            "current_main_pool_n": 40,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 40,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(40, 7),
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 41.1,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 15800000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 17100000.0,
            "record_jackpot_date": "2023-07-08",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Finland's flagship Saturday evening ritual operated by state monopoly Veikkaus Oy since "
                "3 January 1971 (first results in API 10 January 1971). Complete 56-year official API "
                "archive (2,915 draws) documenting 7 distinct historical regimes: 6/40+3 (1971), 6/40+2 "
                "(1972-1980), 7/37+4 (1980-1986), 7/39+0 (early 1986), 7/39+3 (1986-2011), 7/39+2 "
                "(2011-2016), and 7/40+1 (Dec 2016-present)."
            ),
            "source_urls": "https://www.veikkaus.fi/api/draw-results/v1/games/LOTTO/draws/by-week/1971-W01|https://www.veikkaus.fi",
        },
        # =====================================================================
        # ICONIC CATALOGUED EUROPEAN NATIONAL GAMES (metadata; bulk archives unavailable/blocked)
        # =====================================================================
        {
            "game_id": "nl_staatsloterij",
            "operator_id": "nl_nederlandse_loterij",
            "iso2": "NL",
            "game_name": "Staatsloterij (Dutch State Lottery)",
            "native_name": "Staatsloterij",
            "is_national_flagship": True,
            "mechanic_family": "passive_raffle_ticket",
            "draw_mechanism": "digital_rng",
            "launch_year": 1726,
            "end_year": None,
            "status": "active",
            "draw_frequency": "monthly",
            "current_main_pick_k": None,
            "current_main_pool_n": None,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": None,
            "ticket_price_local": 17.5,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 18.9,
            "nominal_rtp_pct": 65.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 30000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 32400000.0,
            "record_jackpot_date": "2025-12-31",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "World's oldest continuously operating national state lottery, founded 4 April 1726 as "
                "Generaliteitsloterij (celebrating its 300th anniversary in 2026). Passive pre-numbered "
                "ticket raffle drawn only from sold tickets (2 letters + 5 digits), famous for the "
                "Oudejaarstrekking (EUR 30M New Year's Eve draw). No public bulk historical API/CSV exposed."
            ),
            "source_urls": "https://staatsloterij.nederlandseloterij.nl|https://en.wikipedia.org/wiki/Staatsloterij",
        },
        {
            "game_id": "nl_lotto",
            "operator_id": "nl_nederlandse_loterij",
            "iso2": "NL",
            "game_name": "Dutch Lotto 6/45",
            "native_name": "Lotto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1974,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 45,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(45, 6),
            "ticket_price_local": 2.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 2.16,
            "nominal_rtp_pct": 52.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 36000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 48000000.0,
            "record_jackpot_date": "2010-05-01",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Netherlands weekly 6/45 + reservegetal lotto operated by Nederlandse Loterij since 1974 "
                "(historically featured a 6-color jackpot ball until 2018). Bulk archive not publicly exposed."
            ),
            "source_urls": "https://lotto.nederlandseloterij.nl",
        },
        {
            "game_id": "pt_lotaria_classica",
            "operator_id": "pt_jogos_santa_casa",
            "iso2": "PT",
            "game_name": "Lotaria Classica (Portuguese Classic Lottery)",
            "native_name": "Lotaria Classica",
            "is_national_flagship": True,
            "mechanic_family": "passive_raffle_ticket",
            "draw_mechanism": "mechanical_gravity_pick",
            "launch_year": 1783,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": None,
            "current_main_pool_n": None,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": 100000,
            "jackpot_odds_denominator": 100000,
            "ticket_price_local": 5.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 5.4,
            "nominal_rtp_pct": 65.0,
            "jackpot_structure": "fixed_prize_table",
            "record_jackpot_local": 12500000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 13500000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Portugal's historic charity lottery created by Royal Decree of Queen Maria I on "
                "18 November 1783 and continuously run by Santa Casa da Misericordia de Lisboa for social "
                "welfare; includes the iconic Lotaria de Natal. No bulk historical CSV/API exposed."
            ),
            "source_urls": "https://www.jogossantacasa.pt|https://pt.wikipedia.org/wiki/Lotaria_Nacional",
        },
        {
            "game_id": "pt_totoloto",
            "operator_id": "pt_jogos_santa_casa",
            "iso2": "PT",
            "game_name": "Portuguese Totoloto",
            "native_name": "Totoloto",
            "is_national_flagship": False,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1985,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 13,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 5) * 13,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 55.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 19000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 20500000.0,
            "record_jackpot_date": None,
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Portuguese national draw game launched 30 March 1985 as 6/49 and reformatted in March 2011 "
                "to 5/49 + 1/13 Numero da Sorte. Bulk historical archive not publicly exposed."
            ),
            "source_urls": "https://www.jogossantacasa.pt/web/SCCartazResult/totolotoNew",
        },
        {
            "game_id": "be_lotto",
            "operator_id": "be_nationale_loterij",
            "iso2": "BE",
            "game_name": "Belgian Lotto 6/45",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1978,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 45,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(45, 6),
            "ticket_price_local": 1.25,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.35,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 13000000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 15000000.0,
            "record_jackpot_date": "2013-12-28",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Belgian National Lottery flagship launched 4 February 1978 (6/42 until 2011, then 6/45+1 "
                "bonus from Oct 2011). Official bulk CSV exports are behind dynamic portal APIs."
            ),
            "source_urls": "https://www.loterie-nationale.be/nos-jeux/lotto/statistiques",
        },
        {
            "game_id": "cz_sportka",
            "operator_id": "cz_sazka",
            "iso2": "CZ",
            "game_name": "Czech Sportka 6/49",
            "native_name": "Sportka",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1957,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 49,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6),
            "ticket_price_local": 20.0,
            "ticket_price_currency": "CZK",
            "ticket_price_usd": 0.85,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 400000000.0,
            "record_jackpot_currency": "CZK",
            "record_jackpot_usd": 20000000.0,
            "record_jackpot_date": "2013-11-03",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Iconic Czech double-draw 6/49 lottery launched 22 April 1957 by Sazka (now Allwyn). "
                "Official `sazka.cz` CSV endpoint returned HTTP 403 WAF block."
            ),
            "source_urls": "https://www.sazka.cz/loterie/sportka",
        },
        {
            "game_id": "gr_tzoker",
            "operator_id": "gr_opap",
            "iso2": "GR",
            "game_name": "Greek Tzoker",
            "native_name": "Tzoker",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1997,
            "end_year": None,
            "status": "active",
            "draw_frequency": "three_times_weekly",
            "current_main_pick_k": 5,
            "current_main_pool_n": 45,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 20,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(45, 5) * 20,
            "ticket_price_local": 1.0,
            "ticket_price_currency": "EUR",
            "ticket_price_usd": 1.08,
            "nominal_rtp_pct": 50.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 19200000.0,
            "record_jackpot_currency": "EUR",
            "record_jackpot_usd": 25500000.0,
            "record_jackpot_date": "2010-04-15",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Greece's flagship Powerball-style 5/45 + 1/20 game operated by OPAP (Allwyn Greece) "
                "since 16 November 1997. Official `api.opap.gr/draws/v3.0/5104` blocked by Akamai HTTP 403."
            ),
            "source_urls": "https://www.opap.gr/en/tzoker",
        },
        {
            "game_id": "gr_lotto",
            "operator_id": "gr_opap",
            "iso2": "GR",
            "game_name": "Greek Lotto 6/49",
            "native_name": "Lotto",
            "is_national_flagship": False,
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
            "jackpot_odds_denominator": comb(49, 6),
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
                "Greek 6/49 lottery launched 5 December 1990 by OPAP (reformatted as EUR 10,000/month for "
                "10 years annuity in 2023). Official `api.opap.gr/draws/v3.0/5103` blocked by Akamai HTTP 403."
            ),
            "source_urls": "https://www.opap.gr/en/lotto",
        },
        {
            "game_id": "se_lotto",
            "operator_id": "se_svenska_spel",
            "iso2": "SE",
            "game_name": "Swedish Lotto 7/35",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1980,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 7,
            "current_main_pool_n": 35,
            "current_bonus_pick_m": 4,
            "current_bonus_pool_b": 35,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(35, 7),
            "ticket_price_local": 3.0,
            "ticket_price_currency": "SEK",
            "ticket_price_usd": 0.28,
            "nominal_rtp_pct": 45.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 237697528.0,
            "record_jackpot_currency": "SEK",
            "record_jackpot_usd": 36000000.0,
            "record_jackpot_date": "2013-04-20",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Sweden's national 7/35 + 4 tillaggsnummer lottery operated by state-owned Svenska Spel "
                "since 6 September 1980 (with Lotto 1, Lotto 2, and Drömvinsten). No public bulk archive API."
            ),
            "source_urls": "https://www.svenskaspel.se/lotto",
        },
        {
            "game_id": "dk_lotto",
            "operator_id": "dk_danske_spil",
            "iso2": "DK",
            "game_name": "Danish Lotto 7/36",
            "native_name": "Lotto",
            "is_national_flagship": True,
            "mechanic_family": "matrix_plus_bonus",
            "draw_mechanism": "digital_rng",
            "launch_year": 1989,
            "end_year": None,
            "status": "active",
            "draw_frequency": "weekly",
            "current_main_pick_k": 7,
            "current_main_pool_n": 36,
            "current_bonus_pick_m": 1,
            "current_bonus_pool_b": 36,
            "bonus_from_same_pool": True,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(36, 7),
            "ticket_price_local": 7.0,
            "ticket_price_currency": "DKK",
            "ticket_price_usd": 1.0,
            "nominal_rtp_pct": 45.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 38564007.0,
            "record_jackpot_currency": "DKK",
            "record_jackpot_usd": 7500000.0,
            "record_jackpot_date": "2008-06-14",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Denmark's Saturday 7/36 + 1 tillaegstal lottery operated by Danske Spil since 7 October 1989. "
                "No public bulk historical archive API."
            ),
            "source_urls": "https://danskespil.dk/lotto",
        },
        {
            "game_id": "ro_loto_649",
            "operator_id": "ro_loteria_romana",
            "iso2": "RO",
            "game_name": "Romanian Loto 6/49",
            "native_name": "Loto 6/49",
            "is_national_flagship": True,
            "mechanic_family": "matrix_draw",
            "draw_mechanism": "mechanical_air_mix",
            "launch_year": 1993,
            "end_year": None,
            "status": "active",
            "draw_frequency": "twice_weekly",
            "current_main_pick_k": 6,
            "current_main_pool_n": 49,
            "current_bonus_pick_m": 0,
            "current_bonus_pool_b": 0,
            "bonus_from_same_pool": False,
            "ticket_space_size": None,
            "jackpot_odds_denominator": comb(49, 6),
            "ticket_price_local": 7.0,
            "ticket_price_currency": "RON",
            "ticket_price_usd": 1.5,
            "nominal_rtp_pct": 45.0,
            "jackpot_structure": "pari_mutuel_rollover",
            "record_jackpot_local": 50096011.76,
            "record_jackpot_currency": "RON",
            "record_jackpot_usd": 10900000.0,
            "record_jackpot_date": "2023-06-25",
            "annual_prize_pool_usd": None,
            "tradition_and_context": (
                "Romania's flagship 6/49 draw game launched August 1993 by state-owned Loteria Romana "
                "(successor to 1906 Loteria de Stat). No public bulk historical CSV endpoint exposed."
            ),
            "source_urls": "https://www.loto.ro",
        },
    ]


def _reg(
    game_id: str,
    idx: int,
    effective_from: str,
    effective_to: str | None,
    main_pick_k: int | None,
    main_pool_n: int | None,
    main_min_val: int | None,
    main_max_val: int | None,
    bonus_pick_m: int,
    bonus_pool_b: int,
    bonus_from_same_pool: bool,
    bonus_min_val: int | None,
    bonus_max_val: int | None,
    ticket_space_size: int | None,
    jackpot_odds_denominator: int | None,
    ticket_price_local: float | None,
    currency_code: str,
    change_notes: str,
    source_url: str,
) -> dict[str, Any]:
    return {
        "regime_id": f"{game_id}_r{idx:02d}",
        "game_id": game_id,
        "effective_from": effective_from,
        "effective_to": effective_to,
        "main_pick_k": main_pick_k,
        "main_pool_n": main_pool_n,
        "main_min_val": main_min_val,
        "main_max_val": main_max_val,
        "bonus_pick_m": bonus_pick_m,
        "bonus_pool_b": bonus_pool_b,
        "bonus_from_same_pool": bonus_from_same_pool,
        "bonus_min_val": bonus_min_val,
        "bonus_max_val": bonus_max_val,
        "ticket_space_size": ticket_space_size,
        "jackpot_odds_denominator": jackpot_odds_denominator,
        "ticket_price_local": ticket_price_local,
        "currency_code": currency_code,
        "change_notes": change_notes,
        "source_url": source_url,
    }


def build_regimes() -> list[dict[str, Any]]:
    """Exact historical rule windows verified empirically against downloaded European draw archives."""
    R: list[dict[str, Any]] = []

    # --- SPAIN ---
    # 1. El Gordo de Navidad (1812-2026)
    g_url = "https://es.wikipedia.org/wiki/Anexo:Sorteo_Extraordinario_de_Navidad"
    R.extend([
        _reg("es_el_gordo_navidad", 1, "1812-12-18", "1969-12-22", None, None, 0, 59999, 0, 0, False, None, None, 60000, 60000, None, "ESP",
             "Historical 19th-20th c. expansion from 25,000 numbers (1812) up to 60,000 numbers (observed max 58856).", g_url),
        _reg("es_el_gordo_navidad", 2, "1970-12-22", "2004-12-22", None, None, 0, 65999, 0, 0, False, None, None, 66000, 66000, 20.0, "EUR",
             "Standardized 66,000-ticket bombo era (00000-65999); transitioned ESP -> EUR in 2002.", g_url),
        _reg("es_el_gordo_navidad", 3, "2005-12-22", "2010-12-22", None, None, 0, 84999, 0, 0, False, None, None, 85000, 85000, 20.0, "EUR",
             "Expanded to 85,000 numbers (00000-84999).", g_url),
        _reg("es_el_gordo_navidad", 4, "2011-12-22", None, None, None, 0, 99999, 0, 0, False, None, None, 100000, 100000, 20.0, "EUR",
             "Expanded to 100,000 numbers (00000-99999); top prize raised to EUR 4M/serie (EUR 400k/decimo).", g_url),
    ])

    # 2. El Nino (1908-2026)
    n_url = "https://www.decimosdeloterias.es/loteria-del-nino/estadisticas/"
    R.extend([
        _reg("es_el_nino", 1, "1908-01-05", "1940-01-05", None, None, 0, 59999, 0, 0, False, None, None, 60000, 60000, None, "ESP",
             "Pre-institutionalization Epiphany draws (1908-1940, Jan 5; observed max 44489).", n_url),
        _reg("es_el_nino", 2, "1941-01-05", "1969-01-05", None, None, 0, 69999, 0, 0, False, None, None, 70000, 70000, None, "ESP",
             "Formalized Sorteo Extraordinario del Nino (1941-1969, Jan 5; observed max 68185).", n_url),
        _reg("es_el_nino", 3, "1970-01-05", None, None, None, 0, 99999, 0, 0, False, None, None, 100000, 100000, 20.0, "EUR",
             "Modern 5-digit multi-bombo era (00000-99999); draw date moved permanently to Jan 6 in 1999.", n_url),
    ])

    # 3. La Primitiva (1985-2026)
    p_url = "https://www.lotoideas.com/primitiva-resultados-historicos-de-todos-los-sorteos/"
    R.extend([
        _reg("es_la_primitiva", 1, "1985-10-17", "1991-06-15", 6, 49, 1, 49, 1, 49, True, 1, 49, None, comb(49, 6), 25.0, "ESP",
             "Modern revival 6/49 + 1 Complementario (same drum); no Reintegro yet.", p_url),
        _reg("es_la_primitiva", 2, "1991-06-20", "2012-10-27", 6, 49, 1, 49, 2, 49, False, 0, 49, None, comb(49, 6), 1.0, "EUR",
             "Reintegro (0-9 separate drum) added 20 June 1991 alongside Complementario (1-49 same drum); jackpot still 6/49.", p_url),
        _reg("es_la_primitiva", 3, "2012-11-01", None, 6, 49, 1, 49, 2, 49, False, 0, 49, None, comb(49, 6) * 10, 1.0, "EUR",
             "Categoria Especial (6 + Reintegro, 1-in-139,838,160) became top jackpot tier; Joker add-on launched Sept 2012.", p_url),
    ])

    # 4. BonoLoto (1988-2026)
    b_url = "https://www.lotoideas.com/bonoloto-resultados-historicos-de-todos-los-sorteos/"
    R.extend([
        _reg("es_bonoloto", 1, "1988-02-28", "1991-06-19", 6, 49, 1, 49, 1, 49, True, 1, 49, None, comb(49, 6), 25.0, "ESP",
             "Launch regime: 6/49 + 1 Complementario (same drum); no Reintegro.", b_url),
        _reg("es_bonoloto", 2, "1991-06-23", None, 6, 49, 1, 49, 2, 49, False, 0, 49, None, comb(49, 6), 0.5, "EUR",
             "Reintegro (0-9 separate drum) added June 1991 alongside Complementario (1-49); jackpot remains 6/49.", b_url),
    ])

    # 5. El Gordo de la Primitiva
    gp_url = "https://www.lotoideas.com/el-gordo-de-la-primitiva-resultados-historicos-de-todos-los-sorteos/"
    R.extend([
        _reg("es_el_gordo_primitiva", 1, "1993-10-31", "2005-01-30", 6, 49, 1, 49, 2, 49, False, 0, 49, None, comb(49, 6), 1.5, "EUR",
             "Legacy 6/49 regime (metadata only; not in LotoIdeas modern sheet).", gp_url),
        _reg("es_el_gordo_primitiva", 2, "2005-02-06", None, 5, 54, 1, 54, 1, 10, False, 0, 9, None, comb(54, 5) * 10, 1.5, "EUR",
             "Modern 5/54 + 1 Numero Clave (0-9 separate drum) weekly Sunday format.", gp_url),
    ])

    # 6. Lototurf
    lt_url = "https://www.lotoideas.com/lototurf-resultados-historicos-de-todos-los-sorteos/"
    R.extend([
        _reg("es_lototurf", 1, "2005-10-23", "2017-12-31", 6, 31, 1, 31, 1, 12, False, 1, 12, None, comb(31, 6) * 12, 1.0, "EUR",
             "6/31 mechanical balls + winning horse (1-12); Reintegro not recorded in sheet before 2018.", lt_url),
        _reg("es_lototurf", 2, "2018-01-07", None, 6, 31, 1, 31, 2, 12, False, 0, 12, None, comb(31, 6) * 12, 1.0, "EUR",
             "6/31 + winning horse (1-12) + Reintegro (0-9) recorded in bonus_numbers.", lt_url),
    ])

    # --- PAN-EUROPEAN ---
    # 7. EuroMillions (exact 3 star regimes)
    em_url = "https://www.fdj.fr/jeux-de-tirage/euromillions-my-million/historique"
    R.extend([
        _reg("eu_euromillions", 1, "2004-02-13", "2011-05-06", 5, 50, 1, 50, 2, 9, False, 1, 9, None, comb(50, 5) * comb(9, 2), 2.0, "EUR",
             "Inaugural regime: 5/50 + 2/9 Lucky Stars (Friday weekly draws).", em_url),
        _reg("eu_euromillions", 2, "2011-05-10", "2016-09-23", 5, 50, 1, 50, 2, 11, False, 1, 11, None, comb(50, 5) * comb(11, 2), 2.0, "EUR",
             "Expanded to 2/11 Lucky Stars and added Tuesday draw (twice weekly).", em_url),
        _reg("eu_euromillions", 3, "2016-09-27", None, 5, 50, 1, 50, 2, 12, False, 1, 12, None, comb(50, 5) * comb(12, 2), 2.5, "EUR",
             "Expanded to 2/12 Lucky Stars (1-in-139,838,160); cap eventually raised to EUR 250M.", em_url),
    ])

    # 8. EuroJackpot (exact 3 Euro-number regimes)
    ej_url = "https://github.com/dev-baris/lottery-archive"
    R.extend([
        _reg("eu_eurojackpot", 1, "2012-03-23", "2014-10-03", 5, 50, 1, 50, 2, 8, False, 1, 8, None, comb(50, 5) * comb(8, 2), 2.0, "EUR",
             "Inaugural regime: 5/50 + 2/8 Euro numbers (Friday weekly).", ej_url),
        _reg("eu_eurojackpot", 2, "2014-10-10", "2022-03-18", 5, 50, 1, 50, 2, 10, False, 1, 10, None, comb(50, 5) * comb(10, 2), 2.0, "EUR",
             "Expanded to 2/10 Euro numbers as Hungary/Czechia/Slovakia joined; EUR 90M cap.", ej_url),
        _reg("eu_eurojackpot", 3, "2022-03-25", None, 5, 50, 1, 50, 2, 12, False, 1, 12, None, comb(50, 5) * comb(12, 2), 2.0, "EUR",
             "Expanded to 2/12 Euro numbers (1-in-139,838,160), EUR 120M cap, and added Tuesday draw.", ej_url),
    ])

    # 9. EuroDreams
    R.append(
        _reg("eu_eurodreams", 1, "2023-11-06", None, 6, 40, 1, 40, 1, 5, False, 1, 5, None, comb(40, 6) * 5, 2.5, "EUR",
             "Launch regime: 6/40 + 1/5 Dream number, Mon/Thu digital RNG draws.", "https://www.fdj.fr/jeux-de-tirage/eurodreams/historique")
    )

    # 10. Vikinglotto (exact 4 regimes verified from Veikkaus official API)
    vk_url = "https://www.veikkaus.fi/api/draw-results/v1/games/VIKING/draws/by-week/1993-W11"
    R.extend([
        _reg("eu_vikinglotto", 1, "1993-03-17", "1997-10-29", 6, 48, 1, 48, 3, 48, True, 1, 48, None, comb(48, 6), None, "EUR",
             "Inaugural Nordic Vikinglotto: 6/48 + 3 supplementary balls from same drum.", vk_url),
        _reg("eu_vikinglotto", 2, "1997-11-12", "2017-05-17", 6, 48, 1, 48, 2, 48, True, 1, 48, None, comb(48, 6), 0.8, "EUR",
             "6/48 + 2 supplementary balls from same drum (Finnish Onnennumero add-on from 2004 in extra_label).", vk_url),
        _reg("eu_vikinglotto", 3, "2017-05-24", "2021-06-02", 6, 48, 1, 48, 1, 8, False, 1, 8, None, comb(48, 6) * 8, 1.0, "EUR",
             "Introduced separate Viking number drum 1-8 (6/48 + 1/8 = 1-in-98.17M).", vk_url),
        _reg("eu_vikinglotto", 4, "2021-06-09", None, 6, 48, 1, 48, 1, 5, False, 1, 5, None, comb(48, 6) * 5, 1.0, "EUR",
             "Reduced Viking number pool from 8 to 5 (6/48 + 1/5 = 1-in-61.36M).", vk_url),
    ])

    # --- FRANCE (FDJ) ---
    fdj_loto_url = "https://www.fdj.fr/jeux-de-tirage/loto/historique"
    R.extend([
        _reg("fr_loto", 1, "1976-05-19", "2008-10-04", 6, 49, 1, 49, 1, 49, True, 1, 49, None, comb(49, 6), 0.6, "EUR",
             "Classic FDJ Loto: 6/49 + 1 boule complementaire (same drum), often 1er & 2eme tirage.", fdj_loto_url),
        _reg("fr_loto", 2, "2008-10-06", None, 5, 49, 1, 49, 1, 10, False, 1, 10, None, comb(49, 5) * 10, 2.2, "EUR",
             "Nouveau Loto: 5/49 + 1/10 Numero Chance (separate drum), Mon/Wed/Sat draws.", fdj_loto_url),
        _reg("fr_super_loto", 1, "1996-05-15", "2008-06-13", 6, 49, 1, 49, 1, 49, True, 1, 49, None, comb(49, 6), 2.0, "EUR",
             "Classic Super Loto: 6/49 + 1 boule complementaire.", fdj_loto_url),
        _reg("fr_super_loto", 2, "2009-02-13", None, 5, 49, 1, 49, 1, 10, False, 1, 10, None, comb(49, 5) * 10, 3.0, "EUR",
             "Modern Super Loto & Grand Loto de Noel: 5/49 + 1/10 Numero Chance.", fdj_loto_url),
        _reg("fr_keno", 1, "1993-09-16", "2025-11-02", 20, 70, 1, 70, 0, 0, False, None, None, None, _keno_top_odds(70, 20, 10), 1.0, "EUR",
             "Classic FDJ Keno: 20 balls drawn from 1-70, twice daily (midi & soir).", "https://www.fdj.fr/jeux-de-tirage/keno/historique"),
        _reg("fr_keno", 2, "2025-11-03", None, 16, 56, 1, 56, 0, 0, False, None, None, None, _keno_top_odds(56, 16, 10), 1.0, "EUR",
             "Reformatted FDJ Keno: 16 balls drawn from 1-56, once daily.", "https://www.fdj.fr/jeux-de-tirage/keno/historique"),
        _reg("fr_crescendo", 1, "2025-11-08", None, 10, 25, 1, 25, 0, 0, False, None, None, None, comb(25, 10), 1.0, "EUR",
             "Launch regime: 10/25 + letter (A-Z) in extra_label, 7 hourly Saturday draws.", "https://www.fdj.fr/jeux-de-tirage/crescendo/historique"),
    ])

    # --- UK ---
    R.extend([
        _reg("gb_lotto", 1, "1994-11-19", "2015-10-07", 6, 49, 1, 49, 1, 49, True, 1, 49, None, comb(49, 6), 1.0, "GBP",
             "Inaugural UK National Lottery Lotto: 6/49 + 1 bonus ball (same drum). Price rose GBP 1 -> GBP 2 in Oct 2013.", "http://lottery.merseyworld.com/"),
        _reg("gb_lotto", 2, "2015-10-10", None, 6, 59, 1, 59, 1, 59, True, 1, 59, None, comb(59, 6), 2.0, "GBP",
             "Expanded pool from 49 to 59 balls (6/59 + 1 bonus), raising jackpot odds 3.22x to 1-in-45,057,474.", "http://lottery.merseyworld.com/"),
        _reg("gb_thunderball", 1, "1999-06-12", "2010-05-08", 5, 34, 1, 34, 1, 14, False, 1, 14, None, comb(34, 5) * 14, 1.0, "GBP",
             "Launch regime: 5/34 + 1/14 Thunderball (GBP 250k fixed top prize).", "https://www.lottery.co.uk/thunderball/results/archive-1999"),
        _reg("gb_thunderball", 2, "2010-05-12", None, 5, 39, 1, 39, 1, 14, False, 1, 14, None, comb(39, 5) * 14, 1.0, "GBP",
             "Expanded main pool 34 -> 39 (5/39 + 1/14); top prize doubled to GBP 500k.", "https://www.lottery.co.uk/thunderball/results/archive-2010"),
        _reg("gb_set_for_life", 1, "2019-03-18", None, 5, 47, 1, 47, 1, 10, False, 1, 10, None, comb(47, 5) * 10, 1.5, "GBP",
             "Launch regime: 5/47 + 1/10 Life Ball (GBP 10k/month for 30 years).", "https://www.lottery.co.uk/set-for-life/results/archive-2019"),
    ])

    # --- IRELAND (ALL 5 REGIMES!) ---
    ie_url = "https://www.irishlottery.com/archive-1988"
    R.extend([
        _reg("ie_lotto", 1, "1988-04-16", "1992-08-19", 6, 36, 1, 36, 0, 0, False, None, None, None, comb(36, 6), 0.5, "IEP",
             "Inaugural 6/36 (no bonus ball); famously bought out in May 1992 by Klincewicz syndicate.", ie_url),
        _reg("ie_lotto", 2, "1992-08-22", "1994-09-21", 6, 39, 1, 39, 1, 39, True, 1, 39, None, comb(39, 6), 0.75, "IEP",
             "Expanded 36 -> 39 and introduced 1 bonus ball (same drum) in direct response to 1992 syndicate buyout.", ie_url),
        _reg("ie_lotto", 3, "1994-09-24", "2006-11-01", 6, 42, 1, 42, 1, 42, True, 1, 42, None, comb(42, 6), 1.0, "EUR",
             "Expanded 39 -> 42 (6/42 + 1 bonus); IEP -> EUR conversion in 2002.", ie_url),
        _reg("ie_lotto", 4, "2006-11-04", "2015-09-02", 6, 45, 1, 45, 1, 45, True, 1, 45, None, comb(45, 6), 1.5, "EUR",
             "Expanded 42 -> 45 (6/45 + 1 bonus).", ie_url),
        _reg("ie_lotto", 5, "2015-09-05", None, 6, 47, 1, 47, 1, 47, True, 1, 47, None, comb(47, 6), 2.0, "EUR",
             "Expanded 45 -> 47 (6/47 + 1 bonus, 1-in-10,737,573).", ie_url),
    ])

    # --- GERMANY ---
    de_url = "https://github.com/daowa89/lottery-archive"
    R.extend([
        _reg("de_lotto_6aus49", 1, "1955-10-09", "1991-11-30", 6, 49, 1, 49, 0, 0, False, None, None, None, comb(49, 6), 0.5, "DEM",
             "Pre-Superzahl 6aus49 era (1955-1991); main 6/49 archived.", de_url),
        _reg("de_lotto_6aus49", 2, "1991-12-07", None, 6, 49, 1, 49, 1, 10, False, 0, 9, None, comb(49, 6) * 10, 1.2, "EUR",
             "Superzahl (0-9 separate drum) introduced 7 Dec 1991 for jackpot tier (1-in-139,838,160).", de_url),
    ])

    # --- ITALY ---
    it_l_url = "https://www.brightstarlottery.it/STORICO_ESTRAZIONI_LOTTO/storico.zip"
    it_s_url = "https://github.com/federicodiluca/la-scimmia-vince"
    R.extend([
        _reg("it_lotto_ruote", 1, "1939-01-07", "2005-05-03", 5, 90, 1, 90, 0, 0, False, None, None, None, comb(90, 5), 1.0, "EUR",
             "10 historic Italian city wheels (BA, CA, FI, GE, MI, NA, PA, RM, TO, VE), 5/90 per wheel in drawn order.", it_l_url),
        _reg("it_lotto_ruote", 2, "2005-05-04", None, 5, 90, 1, 90, 0, 0, False, None, None, None, comb(90, 5), 1.0, "EUR",
             "11 wheels: added Ruota Nazionale (RN) on 4 May 2005; transitioned to automated Venus air-mix machines 2005-2009.", it_l_url),
        _reg("it_superenalotto", 1, "1997-12-03", "2006-03-25", 6, 90, 1, 90, 1, 90, True, 1, 90, None, comb(90, 6), 0.5, "EUR",
             "6/90 + 1 Jolly (same drum / Lotto-wheel derived before July 2009); no SuperStar yet.", it_s_url),
        _reg("it_superenalotto", 2, "2006-03-28", None, 6, 90, 1, 90, 2, 90, False, 1, 90, None, comb(90, 6), 1.0, "EUR",
             "6/90 + 1 Jolly (same pool) + 1 SuperStar (1-90 separate drum) introduced 28 March 2006; dedicated machine draws from 1 July 2009.", it_s_url),
    ])

    # --- AUSTRIA & SWITZERLAND ---
    R.append(
        _reg("at_lotto_6aus45", 1, "1986-09-07", None, 6, 45, 1, 45, 1, 45, True, 1, 45, None, comb(45, 6), 1.5, "EUR",
             "Single unchanged 40-year regime: 6/45 + 1 Zusatzzahl (same drum).", "https://github.com/daowa89/lottery-archive")
    )
    ch_url = "https://github.com/damoiser/swisslos"
    R.extend([
        _reg("ch_swiss_lotto", 1, "1970-01-10", "1979-03-31", 6, 40, 1, 40, 1, 40, True, 1, 40, None, comb(40, 6), 1.0, "CHF",
             "Inaugural Swiss Lotto: 6/40 + 1 Zusatzzahl (same drum).", ch_url),
        _reg("ch_swiss_lotto", 2, "1979-04-07", "1985-12-28", 6, 42, 1, 42, 1, 42, True, 1, 42, None, comb(42, 6), 1.0, "CHF",
             "Expanded 40 -> 42 (6/42 + 1 Zusatzzahl).", ch_url),
        _reg("ch_swiss_lotto", 3, "1986-01-04", "2013-01-09", 6, 45, 1, 45, 1, 45, True, 1, 45, None, comb(45, 6), 2.0, "CHF",
             "Expanded 42 -> 45 (6/45 + 1 Zusatzzahl) on 4 January 1986.", ch_url),
        _reg("ch_swiss_lotto", 4, "2013-01-12", None, 6, 42, 1, 42, 1, 6, False, 1, 6, None, comb(42, 6) * 6, 2.5, "CHF",
             "Reformatted to 6/42 + 1/6 Gluckszahl (separate drum, 1-in-31,474,716).", ch_url),
    ])

    # --- POLAND ---
    R.extend([
        _reg("pl_lotto", 1, "1957-01-27", None, 6, 49, 1, 49, 0, 0, False, None, None, None, comb(49, 6), 3.0, "PLN",
             "Unchanged 70-year pure 6/49 regime.", "http://www.mbnet.com.pl/dl.txt"),
        _reg("pl_mini_lotto", 1, "1976-03-31", "1978-12-27", 5, 49, 1, 49, 0, 0, False, None, None, None, comb(49, 5), 2.0, "PLN",
             "Inaugural Express Lotek 5/49 regime (Draws #1-#128).", "http://www.mbnet.com.pl/el.txt"),
        _reg("pl_mini_lotto", 2, "1979-01-03", None, 5, 42, 1, 42, 0, 0, False, None, None, None, comb(42, 5), 2.0, "PLN",
             "Pool reduced 49 -> 42 (5/42) from Draw #129 (3 January 1979) to present.", "http://www.mbnet.com.pl/el.txt"),
        _reg("pl_multi_multi", 1, "1996-03-18", None, 20, 80, 1, 80, 0, 0, False, None, None, None, _keno_top_odds(80, 20, 10), 2.5, "PLN",
             "Unchanged 30-year 20/80 regime.", "http://www.mbnet.com.pl/ml.txt"),
    ])

    # --- HUNGARY ---
    R.extend([
        _reg("hu_otoslotto", 1, "1957-03-07", None, 5, 90, 1, 90, 0, 0, False, None, None, None, comb(90, 5), 400.0, "HUF",
             "Unchanged 70-year pure 5/90 regime.", "https://bet.szerencsejatek.hu/cmsfiles/otos.csv"),
        _reg("hu_hatoslotto", 1, "1988-10-25", "2007-07-22", 6, 45, 1, 45, 1, 45, True, 1, 45, None, comb(45, 6), 150.0, "HUF",
             "6/45 + 1 potszam (supplementary ball from same drum).", "https://bet.szerencsejatek.hu/cmsfiles/hatos.csv"),
        _reg("hu_hatoslotto", 2, "2007-07-29", None, 6, 45, 1, 45, 0, 0, False, None, None, None, comb(45, 6), 400.0, "HUF",
             "Potszam removed 29 July 2007; pure 6/45 regime.", "https://bet.szerencsejatek.hu/cmsfiles/hatos.csv"),
        _reg("hu_skandinav_lotto", 1, "1999-10-13", None, 7, 35, 1, 35, 0, 0, False, None, None, None, comb(35, 7), 400.0, "HUF",
             "Pure 7/35 drawn twice each Wednesday (mechanical seq=1 & manual seq=2).", "https://bet.szerencsejatek.hu/cmsfiles/skandi.csv"),
        _reg("hu_keno", 1, "1996-03-18", None, 20, 80, 1, 80, 0, 0, False, None, None, None, _keno_top_odds(80, 20, 10), 300.0, "HUF",
             "Unchanged 20/80 Keno regime (Mon-Fri 1996-Oct 1998, daily thereafter).", "https://bet.szerencsejatek.hu/cmsfiles/keno.csv"),
        _reg("hu_joker", 1, "1995-01-07", None, None, None, 0, 999999, 0, 0, False, None, None, 1000000, 1000000, 400.0, "HUF",
             "6-digit ordered number draw (000000-999999).", "https://bet.szerencsejatek.hu/cmsfiles/joker.csv"),
    ])

    # --- NORWAY ---
    no_url = "https://api.norsk-tipping.no/LotteryGameInfo/v2/api/results/lotto"
    R.extend([
        _reg("no_lotto", 1, "2011-08-27", "2015-03-14", 7, 34, 1, 34, 3, 34, True, 1, 34, None, comb(34, 7), 4.0, "NOK",
             "7/34 + 3 tilleggstall (same drum); earliest API-populated winning numbers start 2011-08-27.", no_url),
        _reg("no_lotto", 2, "2015-03-21", None, 7, 34, 1, 34, 1, 34, True, 1, 34, None, comb(34, 7), 5.0, "NOK",
             "Reduced supplementary tilleggstall from 3 to 1 on 21 March 2015 (7/34 + 1).", no_url),
    ])

    # --- FINLAND (ALL 7 EXACT VEIKKAUS REGIMES!) ---
    fi_url = "https://www.veikkaus.fi/api/draw-results/v1/games/LOTTO/draws/by-week/1971-W01"
    R.extend([
        _reg("fi_lotto", 1, "1971-01-10", "1971-12-29", 6, 40, 1, 40, 3, 40, True, 1, 40, None, comb(40, 6), 0.5, "FIM",
             "Inaugural year 1971: 6/40 + 3 varanumero (same drum).", fi_url),
        _reg("fi_lotto", 2, "1972-01-02", "1980-09-27", 6, 40, 1, 40, 2, 40, True, 1, 40, None, comb(40, 6), 1.0, "FIM",
             "6/40 + 2 varanumero (same drum).", fi_url),
        _reg("fi_lotto", 3, "1980-10-04", "1986-01-04", 7, 37, 1, 37, 4, 37, True, 1, 37, None, comb(37, 7), 1.0, "FIM",
             "Switched to 7/37 + 4 varanumero (same drum).", fi_url),
        _reg("fi_lotto", 4, "1986-01-11", "1986-04-19", 7, 39, 1, 39, 0, 0, False, None, None, None, comb(39, 7), 2.0, "FIM",
             "Brief 15-week transitional 7/39 regime with 0 supplementary numbers.", fi_url),
        _reg("fi_lotto", 5, "1986-04-26", "2011-10-09", 7, 39, 1, 39, 3, 39, True, 1, 39, None, comb(39, 7), 0.8, "EUR",
             "Long-running 7/39 + 3 varanumero (same drum); FIM -> EUR conversion in 2002.", fi_url),
        _reg("fi_lotto", 6, "2011-10-15", "2016-11-26", 7, 39, 1, 39, 2, 39, True, 1, 39, None, comb(39, 7), 1.0, "EUR",
             "Reduced supplementary balls 3 -> 2 (7/39 + 2).", fi_url),
        _reg("fi_lotto", 7, "2016-12-03", None, 7, 40, 1, 40, 1, 40, True, 1, 40, None, comb(40, 7), 1.0, "EUR",
             "Expanded main pool 39 -> 40 with 1 lisanumero (7/40 + 1); optional Plus-numero (1-30) in extra_label from Jan 2018.", fi_url),
    ])

    return R
