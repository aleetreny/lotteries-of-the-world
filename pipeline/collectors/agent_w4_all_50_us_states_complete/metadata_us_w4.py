"""Canonical games and empirically verified game_rule_regimes metadata for ALL 82 brand-new
Wave-4 US lottery games across 38 US operators (activating all 19 previously zero-draw US
jurisdictions -> 46/46 = 100% active US lottery states + DC, plus 32 major high-volume games
in existing US states and 2 MUSL national games).
"""

from __future__ import annotations

import math
from typing import Any

LC = "https://www.lotterycorner.com"


def _g(
    game_id: str,
    operator_id: str,
    game_name: str,
    native_name: str,
    mechanic_family: str,
    draw_mechanism: str,
    launch_year: int,
    draw_frequency: str,
    k: int,
    n: int,
    odds: int | None,
    price_local: float | None,
    rtp: float | None,
    jp_struct: str,
    context: str,
    urls: str,
    *,
    is_flagship: bool = False,
    end_year: int | None = None,
    status: str = "active",
    m: int = 0,
    b: int = 0,
    same_pool: bool = False,
    ticket_space: int | None = None,
    rec_jp_local: float | None = None,
    rec_jp_usd: float | None = None,
    rec_jp_date: str = "",
) -> dict[str, Any]:
    return {
        "game_id": game_id,
        "operator_id": operator_id,
        "iso2": "US",
        "game_name": game_name,
        "native_name": native_name,
        "is_national_flagship": is_flagship,
        "mechanic_family": mechanic_family,
        "draw_mechanism": draw_mechanism,
        "launch_year": launch_year,
        "end_year": end_year,
        "status": status,
        "draw_frequency": draw_frequency,
        "current_main_pick_k": k,
        "current_main_pool_n": n,
        "current_bonus_pick_m": m,
        "current_bonus_pool_b": b,
        "bonus_from_same_pool": same_pool,
        "ticket_space_size": ticket_space,
        "jackpot_odds_denominator": odds,
        "ticket_price_local": price_local,
        "ticket_price_currency": "USD",
        "ticket_price_usd": price_local,
        "nominal_rtp_pct": rtp,
        "jackpot_structure": jp_struct,
        "record_jackpot_local": rec_jp_local,
        "record_jackpot_currency": "USD" if rec_jp_local else "",
        "record_jackpot_usd": rec_jp_usd,
        "record_jackpot_date": rec_jp_date,
        "annual_prize_pool_usd": None,
        "tradition_and_context": context,
        "source_urls": urls,
    }


def _r(
    regime_id: str,
    game_id: str,
    eff_from: str,
    eff_to: str,
    k: int,
    n: int,
    min_v: int,
    max_v: int,
    odds: int | None,
    price: float | None,
    notes: str,
    url: str,
    *,
    m: int = 0,
    b: int = 0,
    same_pool: bool = False,
    b_min: int | None = None,
    b_max: int | None = None,
    ticket_space: int | None = None,
) -> dict[str, Any]:
    return {
        "regime_id": regime_id,
        "game_id": game_id,
        "effective_from": eff_from,
        "effective_to": eff_to,
        "main_pick_k": k,
        "main_pool_n": n,
        "main_min_val": min_v,
        "main_max_val": max_v,
        "bonus_pick_m": m,
        "bonus_pool_b": b,
        "bonus_from_same_pool": same_pool,
        "bonus_min_val": b_min,
        "bonus_max_val": b_max,
        "ticket_space_size": ticket_space,
        "jackpot_odds_denominator": odds,
        "ticket_price_local": price,
        "currency_code": "USD",
        "change_notes": notes,
        "source_url": url,
    }


def _digits_game(
    gid: str,
    op: str,
    name: str,
    native: str,
    launch_year: int,
    freq: str,
    k: int,
    context: str,
    urls: str,
    *,
    mech: str = "mixed_historical",
    end_year: int | None = None,
    status: str = "active",
    top_prize: float | None = None,
) -> dict[str, Any]:
    space = 10**k
    if top_prize is None:
        top_prize = {2: 50.0, 3: 500.0, 4: 5000.0, 5: 50000.0}[k]
    return _g(
        gid, op, name, native, "digits_draw", mech, launch_year, freq,
        k, 10, space, 1.0, 50.0, "fixed_prize_table", context, urls,
        end_year=end_year, status=status, ticket_space=space,
        rec_jp_local=top_prize, rec_jp_usd=top_prize,
    )


def _cashpop_game(
    gid: str,
    op: str,
    name: str,
    launch_year: int,
    freq: str,
    context: str,
    urls: str,
) -> dict[str, Any]:
    return _g(
        gid, op, name, "Cash Pop", "matrix_draw", "digital_rng", launch_year, freq,
        1, 15, 15, 1.0, 60.0, "fixed_prize_table", context, urls,
        rec_jp_local=2500.0, rec_jp_usd=2500.0,
    )


def build_us_w4_games() -> list[dict[str, Any]]:
    return [
        # ==================== 19 PREVIOUSLY ZERO-DRAW US JURISDICTIONS ====================
        # 1. ARKANSAS (AR)
        _g(
            "us_ar_natural_state_jackpot", "us_arkansas_lottery",
            "Arkansas Natural State Jackpot", "Natural State Jackpot",
            "matrix_draw", "digital_rng", 2012, "daily", 5, 39, math.comb(39, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Arkansas Scholarship Lottery's flagship in-state 5/39 rolling jackpot game launched Aug 27, 2012 (Mon-Sat through 2024, expanded to daily draws in 2025; >4,570 draws in unbroken 5/39 regime).",
            f"{LC}/ar/natural-state-jackpot|https://www.myarkansaslottery.com/",
        ),
        _g(
            "us_ar_lotto", "us_arkansas_lottery",
            "Arkansas LOTTO", "LOTTO (Arkansas)",
            "matrix_plus_bonus", "digital_rng", 2022, "twice_weekly", 6, 40, math.comb(40, 6), 2.0, 50.0,
            "pari_mutuel_rollover",
            "Arkansas Scholarship Lottery's Wed/Sat 6/40 + 1 same-pool Bonus Number state jackpot game launched Sep 21, 2022 (1 in 3,838,380 jackpot odds).",
            f"{LC}/ar/lotto|https://www.myarkansaslottery.com/",
            m=1, b=40, same_pool=True,
        ),
        _digits_game(
            "us_ar_cash_3", "us_arkansas_lottery", "Arkansas Cash 3", "Cash 3 (Arkansas)",
            2009, "twice_daily", 3,
            "Arkansas Scholarship Lottery twice-daily 3-digit draw (Midday & Evening) running since Dec 14, 2009 (>11,500 draws).",
            f"{LC}/ar/cash-3-evening|{LC}/ar/cash-3-midday|https://www.myarkansaslottery.com/",
            mech="digital_rng",
        ),
        _digits_game(
            "us_ar_cash_4", "us_arkansas_lottery", "Arkansas Cash 4", "Cash 4 (Arkansas)",
            2010, "twice_daily", 4,
            "Arkansas Scholarship Lottery twice-daily 4-digit draw (Midday & Evening) running since July 12, 2010 (>11,100 draws).",
            f"{LC}/ar/cash-4-evening|{LC}/ar/cash-4-midday|https://www.myarkansaslottery.com/",
            mech="digital_rng",
        ),

        # 2. DISTRICT OF COLUMBIA (DC)
        _digits_game(
            "us_dc_dc_2", "us_dc_lottery", "DC 2", "DC 2",
            2018, "twice_daily", 2,
            "DC Lottery twice-daily 2-digit numbers draw (00-99) operating Oct 11, 2018 through retirement on Feb 21, 2026 (>5,380 draws).",
            f"{LC}/dc/dc-2-evening|{LC}/dc/dc-2-midday|https://dclottery.com/",
            mech="digital_rng", end_year=2026, status="retired",
        ),
        _digits_game(
            "us_dc_dc_3", "us_dc_lottery", "DC 3 (Lucky Numbers)", "DC 3",
            1983, "twice_daily", 3,
            "DC Lottery's flagship 3-digit daily numbers game (originally Lucky Numbers) running continuously since Aug 22, 1983 (Midday added Nov 9, 1992; >27,390 draws across 44 years).",
            f"{LC}/dc/dc-3-evening|{LC}/dc/dc-3-midday|https://dclottery.com/",
        ),
        _digits_game(
            "us_dc_dc_4", "us_dc_lottery", "DC 4", "DC 4",
            1985, "twice_daily", 4,
            "DC Lottery's flagship 4-digit numbers draw running continuously since March 25, 1985 (Midday added Nov 9, 1992; >26,910 draws across 42 years).",
            f"{LC}/dc/dc-4-evening|{LC}/dc/dc-4-midday|https://dclottery.com/",
        ),
        _digits_game(
            "us_dc_dc_5", "us_dc_lottery", "DC 5", "DC 5",
            2009, "twice_daily", 5,
            "DC Lottery's twice-daily 5-digit numbers draw running since July 19, 2009 ($50,000 straight top prize; >12,720 draws).",
            f"{LC}/dc/dc-5-evening|{LC}/dc/dc-5-midday|https://dclottery.com/",
        ),

        # 3. IDAHO (ID)
        _g(
            "us_id_idaho_cash", "us_idaho_lottery",
            "Idaho Cash", "Idaho Cash",
            "matrix_draw", "digital_rng", 2017, "daily", 5, 45, math.comb(45, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Idaho Lottery's flagship in-state 5/45 rolling jackpot game launched March 8, 2017 (expanded from twice-weekly to daily draws in 2021; 1 in 1,221,759 odds).",
            f"{LC}/id/idaho-cash|https://www.idaholottery.com",
        ),
        _g(
            "us_id_weekly_grand", "us_idaho_lottery",
            "Idaho Weekly Grand", "Weekly Grand",
            "annuity_matrix", "digital_rng", 2011, "daily", 5, 32, math.comb(32, 5), 2.0, 52.0,
            "guaranteed_annuity",
            "Retired Idaho Lottery 5/32 tax-paid annuity matrix game ($1,000/week for 1 year; 1 in 201,376 odds) operating Aug 20, 2011 through June 21, 2024 (2,169 draws).",
            f"{LC}/id/weekly-grand|https://www.idaholottery.com",
            end_year=2024, status="retired", rec_jp_local=52000.0, rec_jp_usd=52000.0,
        ),
        _g(
            "us_id_5_star_draw", "us_idaho_lottery",
            "Idaho 5 Star Draw", "5 Star Draw",
            "matrix_draw", "digital_rng", 2019, "twice_weekly", 5, 45, math.comb(45, 5), 5.0, 55.0,
            "fixed_prize_table",
            "Retired Idaho Lottery Tue/Fri $5 play 5/45 high-prize draw ($250,000 top prize; 5 lines per ticket) running Oct 1, 2019 through April 4, 2025 (576 draws).",
            f"{LC}/id/5-star-draw|https://www.idaholottery.com",
            end_year=2025, status="retired", rec_jp_local=250000.0, rec_jp_usd=250000.0,
        ),
        _digits_game(
            "us_id_pick_3", "us_idaho_lottery", "Idaho Pick 3", "Pick 3 (Idaho)",
            2000, "twice_daily", 3,
            "Idaho Lottery twice-daily 3-digit draw (Night archived 2001-2026; Day added Feb 16, 2010; >15,270 draws).",
            f"{LC}/id/pick-3-night|{LC}/id/pick-3-day|https://www.idaholottery.com",
            mech="digital_rng",
        ),
        _digits_game(
            "us_id_pick_4", "us_idaho_lottery", "Idaho Pick 4", "Pick 4 (Idaho)",
            2021, "twice_daily", 4,
            "Idaho Lottery twice-daily 4-digit draw (Day & Night) launched Jan 10, 2021 (>4,340 draws).",
            f"{LC}/id/pick-4-day|{LC}/id/pick-4-night|https://www.idaholottery.com",
            mech="digital_rng",
        ),

        # 4. IOWA (IA)
        _digits_game(
            "us_ia_pick_3", "us_iowa_lottery", "Iowa Pick 3", "Pick 3 (Iowa)",
            1998, "twice_daily", 3,
            "Iowa Lottery twice-daily 3-digit numbers draw (Evening since July 13, 1998; Midday added Sep 22, 2003; >18,490 draws).",
            f"{LC}/ia/pick-3-evening|{LC}/ia/pick-3-midday|https://www.ialottery.com/",
            mech="digital_rng",
        ),
        _digits_game(
            "us_ia_pick_4", "us_iowa_lottery", "Iowa Pick 4", "Pick 4 (Iowa)",
            2003, "twice_daily", 4,
            "Iowa Lottery twice-daily 4-digit numbers draw (Midday & Evening) running continuously since Sep 21, 2003 (>16,580 draws).",
            f"{LC}/ia/pick-4-evening|{LC}/ia/pick-4-midday|https://www.ialottery.com/",
            mech="digital_rng",
        ),

        # 5. KANSAS (KS)
        _g(
            "us_ks_super_kansas_cash", "us_kansas_lottery",
            "Super Kansas Cash", "Super Kansas Cash",
            "matrix_plus_bonus", "mixed_historical", 2002, "three_times_weekly", 5, 32,
            math.comb(32, 5) * 25, 1.0, 50.0, "pari_mutuel_rollover",
            "Kansas Lottery's signature Mon/Wed/Sat in-state jackpot game (5/32 + 1/25 Cash Ball, 1 in 5,034,400 single-line odds; 2 plays/$1) running continuously since Feb 18, 2002 (>3,880 draws).",
            f"{LC}/ks/super-cash|https://www.kslottery.com",
            m=1, b=25, same_pool=False,
        ),
        _digits_game(
            "us_ks_pick_3", "us_kansas_lottery", "Kansas Pick 3", "Pick 3 (Kansas)",
            1998, "twice_daily", 3,
            "Kansas Lottery 3-digit numbers game running since July 3, 1998 (single Evening draw through Feb 6, 2016; Midday session added Feb 7, 2016; >14,350 non-duplicate draws).",
            f"{LC}/ks/pick-3-evening|{LC}/ks/pick-3|https://www.kslottery.com",
        ),

        # 6. MAINE (ME — State-exclusive Cash Pop)
        _cashpop_game(
            "us_me_cash_pop", "us_maine_lottery", "Maine Cash Pop",
            2024, "five_times_daily",
            "Maine Lottery state-exclusive 1/15 RNG draw game launched June 2, 2024 across five daily sessions (Early Bird, Brunch, Matinee, Supper Time, Night Owl; >4,650 draws). Maine also co-owns the Tri-State Lotto Commission (ME/NH/VT).",
            f"{LC}/me/cash-pop-early-bird|https://www.mainelottery.com",
        ),

        # 7. MISSISSIPPI (MS)
        _g(
            "us_ms_match_5", "us_mississippi_lottery",
            "Mississippi Match 5", "Mississippi Match 5",
            "matrix_draw", "digital_rng", 2021, "daily", 5, 35, math.comb(35, 5), 2.0, 50.0,
            "pari_mutuel_rollover",
            "Mississippi Lottery Corporation's flagship in-state 5/35 rolling jackpot draw launched April 29, 2021 (expanded to daily draws in 2024; 1 in 324,632 odds).",
            f"{LC}/ms/match-5|https://www.mslottery.com",
        ),
        _digits_game(
            "us_ms_cash_3", "us_mississippi_lottery", "Mississippi Cash 3", "Cash 3 (Mississippi)",
            2020, "twice_daily", 3,
            "Mississippi Lottery Corporation twice-daily 3-digit draw (Evening archived 2021+; Midday added July 31, 2022; >3,780 draws).",
            f"{LC}/ms/cash-3-evening|{LC}/ms/cash-3-midday|https://www.mslottery.com",
            mech="digital_rng",
        ),
        _digits_game(
            "us_ms_cash_4", "us_mississippi_lottery", "Mississippi Cash 4", "Cash 4 (Mississippi)",
            2022, "twice_daily", 4,
            "Mississippi Lottery Corporation twice-daily 4-digit draw launched Jan 10, 2022 (Midday added July 31, 2022; >3,400 draws).",
            f"{LC}/ms/cash-4-evening|{LC}/ms/cash-4-midday|https://www.mslottery.com",
            mech="digital_rng",
        ),
        _cashpop_game(
            "us_ms_cash_pop", "us_mississippi_lottery", "Mississippi Cash Pop",
            2022, "twice_daily",
            "Mississippi Lottery Corporation twice-daily (Midday & Evening) 1/15 RNG draw game launched Nov 20, 2022 (>2,980 draws).",
            f"{LC}/ms/cash-pop-midday|{LC}/ms/cash-pop-evening|https://www.mslottery.com",
        ),

        # 8. MONTANA (MT)
        _g(
            "us_mt_montana_cash", "us_montana_lottery",
            "Montana Cash", "Montana Cash",
            "matrix_draw", "digital_rng", 1991, "twice_weekly", 5, 45, math.comb(45, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Montana Lottery's flagship Wed/Sat in-state rolling jackpot game (archived Nov 21, 1998 to present): ran 5/37 through May 13, 2014 before expanding to 5/45 on May 14, 2014 (1 in 1,221,759 single-line odds).",
            f"{LC}/mt/montana-cash|https://www.montanalottery.com",
        ),
        _g(
            "us_mt_big_sky_bonus", "us_montana_lottery",
            "Montana Big Sky Bonus", "Big Sky Bonus",
            "matrix_plus_bonus", "digital_rng", 2016, "daily", 4, 31, math.comb(31, 4) * 16, 2.0, 50.0,
            "pari_mutuel_rollover",
            "Montana Lottery's daily 4-ball + separate Bonus Ball progressive jackpot game launched April 3, 2016: ran 4/28 + 1/17 (2016-04-03 to 2021-04-24) before transitioning to 4/31 + 1/16 on April 25, 2021 (1 in 503,440 odds).",
            f"{LC}/mt/big-sky-bonus|https://www.montanalottery.com",
            m=1, b=16, same_pool=False,
        ),

        # 9. NEBRASKA (NE)
        _g(
            "us_ne_pick_5", "us_nebraska_lottery",
            "Nebraska Pick 5", "Nebraska Pick 5",
            "matrix_draw", "digital_rng", 1995, "daily", 5, 40, math.comb(40, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Nebraska Lottery's signature in-state daily 5-ball rolling jackpot game (archived 2001-2026, >8,560 draws): ran 5/38 through Aug 12, 2023 before expanding to 5/40 on Aug 13, 2023 (1 in 658,008 odds).",
            f"{LC}/ne/pick-5|https://nelottery.com",
        ),
        _digits_game(
            "us_ne_pick_3", "us_nebraska_lottery", "Nebraska Pick 3", "Nebraska Pick 3",
            2005, "daily", 3,
            "Nebraska Lottery daily evening 3-digit numbers draw running continuously since May 23, 2005 (>7,280 draws).",
            f"{LC}/ne/pick-3|https://nelottery.com",
            mech="digital_rng",
        ),
        _digits_game(
            "us_ne_pick_4", "us_nebraska_lottery", "Nebraska Pick 4", "Nebraska Pick 4",
            2026, "daily", 4,
            "Nebraska Lottery daily 4-digit numbers draw launched Aug 27, 2026.",
            f"{LC}/ne/pick-4|https://nelottery.com",
            mech="digital_rng",
        ),

        # 10. NEW HAMPSHIRE (NH — Tri-State Lotto Commission draw host in Concord, NH; single attribution!)
        _g(
            "us_tristate_megabucks", "us_new_hampshire_lottery",
            "Tri-State Megabucks (NH/ME/VT)", "Tri-State Megabucks Plus",
            "matrix_plus_bonus", "mixed_historical", 1985, "three_times_weekly", 5, 41,
            math.comb(41, 5) * 6, 2.0, 50.0, "pari_mutuel_rollover",
            "America's pioneering multi-state lotto compact (Tri-State Lotto Commission: New Hampshire, Maine, and Vermont, founded 1985; drawings hosted in Concord, NH). Archived 2009-07-29 to present in unbroken 5/41 + 1/6 Megaball matrix (1 in 4,496,388 odds; expanded Mon/Wed/Sat in 2024). Attributed once to us_new_hampshire_lottery to avoid cross-state draw duplication.",
            f"{LC}/nh/tri-state-megabucks-plus|https://www.nhlottery.com",
            m=1, b=6, same_pool=False,
        ),
        _digits_game(
            "us_tristate_pick_3", "us_new_hampshire_lottery",
            "Tri-State Pick 3 (NH/ME/VT)", "Tri-State Pick 3",
            1985, "twice_daily", 3,
            "Tri-State Lotto Commission (New Hampshire, Maine, and Vermont) twice-daily 3-digit numbers draw conducted in Concord, NH: Evening archived Oct 12, 1985 to present (42 years!), Day added June 29, 2003 (>22,910 draws). Attributed once to us_new_hampshire_lottery to prevent cross-state duplication.",
            f"{LC}/nh/tri-state-pick-3-evening|{LC}/nh/tri-state-pick-3-day|https://www.nhlottery.com",
        ),
        _digits_game(
            "us_tristate_pick_4", "us_new_hampshire_lottery",
            "Tri-State Pick 4 (NH/ME/VT)", "Tri-State Pick 4",
            1985, "twice_daily", 4,
            "Tri-State Lotto Commission (New Hampshire, Maine, and Vermont) twice-daily 4-digit numbers draw conducted in Concord, NH: Evening archived Oct 12, 1985 to present (42 years!), Day added June 29, 2003 (>22,910 draws). Attributed once to us_new_hampshire_lottery to prevent cross-state duplication.",
            f"{LC}/nh/tri-state-pick-4-evening|{LC}/nh/tri-state-pick-4-day|https://www.nhlottery.com",
        ),

        # 11. NEW MEXICO (NM)
        _g(
            "us_nm_roadrunner_cash", "us_new_mexico_lottery",
            "New Mexico Roadrunner Cash", "Roadrunner Cash",
            "matrix_draw", "digital_rng", 1998, "daily", 5, 37, math.comb(37, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "New Mexico Lottery Authority's flagship daily in-state 5-ball rolling jackpot game running since Feb 10, 1998 across three verified matrix regimes: 5/31 (1998-2003-10-25), 5/34 (2003-10-26 to 2009-10-03), and 5/37 (2009-10-04+; 1 in 435,897 odds).",
            f"{LC}/nm/road-runner-cash|https://www.nmlottery.com",
        ),
        _digits_game(
            "us_nm_pick_3", "us_new_mexico_lottery", "New Mexico Pick 3", "Pick 3 (New Mexico)",
            2000, "twice_daily", 3,
            "New Mexico Lottery twice-daily 3-digit draw (Evening since Sep 25, 2000; Day added June 9, 2014; >13,220 draws).",
            f"{LC}/nm/pick-3-plus-evening|{LC}/nm/pick-3-plus-day|https://www.nmlottery.com",
            mech="digital_rng",
        ),
        _digits_game(
            "us_nm_pick_4", "us_new_mexico_lottery", "New Mexico Pick 4", "Pick 4 (New Mexico)",
            2019, "twice_daily", 4,
            "New Mexico Lottery twice-daily 4-digit draw (Day & Evening) launched Feb 3, 2019 (>5,750 draws).",
            f"{LC}/nm/pick-4-plus-evening|{LC}/nm/pick-4-plus-day|https://www.nmlottery.com",
            mech="digital_rng",
        ),

        # 12. NORTH DAKOTA (ND — Plains 4-state 2by2 attributed cleanly ONCE to ND!)
        _g(
            "us_2by2", "us_north_dakota_lottery",
            "2by2 (Plains Multi-State: ND/KS/NE/WY)", "2by2",
            "matrix_plus_bonus", "digital_rng", 2002, "daily", 2, 26,
            math.comb(26, 2) * math.comb(26, 2), 1.0, 50.0, "fixed_prize_table",
            "MUSL Plains regional daily dual-pool matrix draw (2 Red balls from 1-26 in main_numbers + 2 independent White balls from 1-26 in bonus_numbers; exact 1 in 105,625 top prize of $22,000, doubled to $44,000 on Tuesdays; 8,403 draws 2002-2026). Sold across ND, KS, NE, and WY; attributed once to us_north_dakota_lottery (which exclusively operates multi-state games) to prevent cross-state duplication while KS/NE/WY carry their own state-exclusive flagships.",
            f"{LC}/nd/2by2|https://www.lottery.nd.gov",
            m=2, b=26, same_pool=False, rec_jp_local=22000.0, rec_jp_usd=22000.0,
        ),

        # 13. OKLAHOMA (OK)
        _g(
            "us_ok_cash_5", "us_oklahoma_lottery",
            "Oklahoma Cash 5", "Cash 5 (Oklahoma)",
            "matrix_draw", "digital_rng", 2006, "daily", 5, 36, math.comb(36, 5), 1.0, 50.0,
            "fixed_prize_table",
            "Oklahoma Lottery's flagship daily 5/36 draw ($25,000 fixed top prize; 1 in 376,992 odds) running in an unbroken 5/36 regime since Sep 5, 2006 (>6,770 draws).",
            f"{LC}/ok/cash-5|https://www.lottery.ok.gov",
            rec_jp_local=25000.0, rec_jp_usd=25000.0,
        ),
        _digits_game(
            "us_ok_pick_3", "us_oklahoma_lottery", "Oklahoma Pick 3", "Pick 3 (Oklahoma)",
            2005, "daily", 3,
            "Oklahoma Lottery daily 3-digit numbers draw running continuously since the state lottery's launch on Nov 10, 2005 (>7,700 draws).",
            f"{LC}/ok/pick-3|https://www.lottery.ok.gov",
            mech="digital_rng",
        ),

        # 14. RHODE ISLAND (RI)
        _g(
            "us_ri_wild_money", "us_rhode_island_lottery",
            "Rhode Island Wild Money", "Wild Money",
            "matrix_plus_bonus", "mixed_historical", 2002, "daily", 5, 38, math.comb(38, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Rhode Island Lottery's flagship in-state rolling jackpot game (+1 same-pool Extra ball for secondary prize tiers) running since Jan 22, 2002: Tue/Thu/Sat 5/35 through July 13, 2020, expanded to daily 5/38 on July 14, 2020 (1 in 501,942 odds).",
            f"{LC}/ri/wild-money|https://www.rilot.com/",
            m=1, b=38, same_pool=True,
        ),
        _digits_game(
            "us_ri_numbers", "us_rhode_island_lottery", "Rhode Island The Numbers", "The Numbers",
            1976, "twice_daily", 4,
            "Rhode Island Lottery's classic 4-digit daily numbers game (Evening archived 2001-2026; Midday added May 11, 2014; >14,080 draws).",
            f"{LC}/ri/numbers-game-evening|{LC}/ri/numbers-game-midday|https://www.rilot.com/",
        ),

        # 15. SOUTH DAKOTA (SD)
        _g(
            "us_sd_dakota_cash", "us_south_dakota_lottery",
            "South Dakota Dakota Cash", "Dakota Cash",
            "matrix_draw", "digital_rng", 1993, "twice_weekly", 5, 35, math.comb(35, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "South Dakota Lottery's signature Wed/Sat in-state 5/35 rolling jackpot draw (1 in 324,632 odds; archived July 4, 1998 to present in an unbroken 5/35 regime, 2,972 draws).",
            f"{LC}/sd/dakota-cash|https://lottery.sd.gov",
        ),

        # 16. TENNESSEE (TN)
        _g(
            "us_tn_tennessee_cash", "us_tennessee_lottery",
            "Tennessee Cash", "Tennessee Cash",
            "matrix_plus_bonus", "digital_rng", 2010, "three_times_weekly", 5, 35,
            math.comb(35, 5) * 5, 1.0, 50.0, "pari_mutuel_rollover",
            "Tennessee Education Lottery's flagship Mon/Wed/Fri in-state jackpot game (5/35 + 1/5 Cash Ball; 1 in 1,623,160 odds) running in an unbroken single regime since Oct 4, 2010 (2,538 draws).",
            f"{LC}/tn/tennessee-cash|https://www.tnlottery.com",
            m=1, b=5, same_pool=False,
        ),
        _g(
            "us_tn_daily_tennessee_jackpot", "us_tennessee_lottery",
            "Daily Tennessee Jackpot", "Daily Tennessee Jackpot",
            "matrix_draw", "digital_rng", 2023, "daily", 5, 38, math.comb(38, 5), 1.0, 50.0,
            "pari_mutuel_rollover",
            "Tennessee Education Lottery's daily 5/38 progressive jackpot game launched Jan 18, 2023 (1 in 501,942 odds; >1,430 draws).",
            f"{LC}/tn/daily-tennessee-jackpot|https://www.tnlottery.com",
        ),
        _digits_game(
            "us_tn_cash_3", "us_tennessee_lottery", "Tennessee Cash 3", "Cash 3 (Tennessee)",
            2004, "thrice_daily", 3,
            "Tennessee Education Lottery thrice-daily 3-digit numbers draw (Evening since March 1, 2004; Midday since Nov 21, 2005; Morning since Oct 19, 2013; >19,050 draws).",
            f"{LC}/tn/cash-3-evening|{LC}/tn/cash-3-midday|{LC}/tn/cash-3-morning|https://www.tnlottery.com",
        ),
        _digits_game(
            "us_tn_cash_4", "us_tennessee_lottery", "Tennessee Cash 4", "Cash 4 (Tennessee)",
            2005, "thrice_daily", 4,
            "Tennessee Education Lottery thrice-daily 4-digit numbers draw (Evening since April 18, 2005; Midday since Nov 21, 2005; Morning since Oct 19, 2013; >18,630 draws).",
            f"{LC}/tn/cash-4-evening|{LC}/tn/cash-4-midday|{LC}/tn/cash-4-morning|https://www.tnlottery.com",
        ),

        # 17. VERMONT (VT — Tri-State Gimme 5 attributed cleanly ONCE to VT!)
        _g(
            "us_tristate_gimme_5", "us_vermont_lottery",
            "Tri-State Gimme 5 (VT/NH/ME)", "Tri-State Gimme 5",
            "matrix_draw", "digital_rng", 2013, "five_times_weekly", 5, 39, math.comb(39, 5), 1.0, 50.0,
            "fixed_prize_table",
            "Tri-State Lotto Commission (Vermont, New Hampshire, and Maine) 5/39 draw game ($100,000 top prize; 1 in 575,757 odds) launched May 15, 2013 (Mon/Wed/Fri through 2020, expanded Mon-Fri in Aug 2020; 2,800 draws). Attributed once to co-owner us_vermont_lottery to prevent cross-state duplication across ME/NH/VT.",
            f"{LC}/vt/gimme-5|https://vtlottery.com",
            rec_jp_local=100000.0, rec_jp_usd=100000.0,
        ),

        # 18. WEST VIRGINIA (WV)
        _g(
            "us_wv_cash_25", "us_west_virginia_lottery",
            "West Virginia Cash 25", "Cash 25",
            "matrix_draw", "mechanical_air_mix", 1998, "four_times_weekly", 6, 25, math.comb(25, 6), 1.0, 50.0,
            "fixed_prize_table",
            "West Virginia Lottery's distinctive Mon/Tue/Thu/Fri 6/25 draw ($25,000 fixed top prize; 1 in 177,100 odds) running in an unbroken 6/25 regime (archived 2001-2026, 5,419 draws).",
            f"{LC}/wv/cash-25|https://wvlottery.com",
            rec_jp_local=25000.0, rec_jp_usd=25000.0,
        ),
        _digits_game(
            "us_wv_daily_3", "us_west_virginia_lottery", "West Virginia Daily 3", "Daily 3 (West Virginia)",
            1986, "six_times_weekly", 3,
            "West Virginia Lottery Mon-Sat 3-digit daily numbers draw (archived 2001-2026, >8,120 draws).",
            f"{LC}/wv/daily-3|https://wvlottery.com",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_wv_daily_4", "us_west_virginia_lottery", "West Virginia Daily 4", "Daily 4 (West Virginia)",
            1994, "six_times_weekly", 4,
            "West Virginia Lottery Mon-Sat 4-digit daily numbers draw (archived 2001-2026, >8,120 draws).",
            f"{LC}/wv/daily-4|https://wvlottery.com",
            mech="mechanical_air_mix",
        ),

        # 19. WYOMING (WY)
        _g(
            "us_wy_cowboy_draw", "us_wyoming_lottery",
            "WyoLotto Cowboy Draw", "Cowboy Draw",
            "matrix_draw", "digital_rng", 2015, "twice_weekly", 5, 45, math.comb(45, 5), 5.0, 50.0,
            "pari_mutuel_rollover",
            "Wyoming Lottery Corporation's (WyoLotto) signature Mon/Thu in-state 5/45 rolling jackpot draw launched April 16, 2015 ($5 ticket yields 2 plays = 1 in 610,880 per ticket; 1 in 1,221,759 per line; 1,220 draws).",
            f"{LC}/wy/cowboy-draw|https://www.wyolotto.com",
        ),

        # ==================== MUSL NATIONAL MULTI-STATE GAMES ====================
        _g(
            "us_lotto_america", "us_musl_powerball",
            "Lotto America", "Lotto America",
            "matrix_plus_bonus", "digital_rng", 2017, "three_times_weekly", 5, 52,
            math.comb(52, 5) * 10, 1.0, 50.0, "pari_mutuel_rollover",
            "Multi-State Lottery Association (MUSL) 13-jurisdiction successor to Hot Lotto (5/52 + 1/10 Star Ball; 1 in 25,989,600 odds), launched Nov 15, 2017 (expanded from Wed/Sat to Mon/Wed/Sat in July 2022; 1,182 draws). Attributed once to us_musl_powerball.",
            f"{LC}/ks/lotto-america|https://www.powerball.com/lotto-america",
            m=1, b=10, same_pool=False,
        ),
        _g(
            "us_hot_lotto", "us_musl_powerball",
            "Hot Lotto (Retired — MUSL)", "Hot Lotto",
            "matrix_plus_bonus", "mixed_historical", 2002, "twice_weekly", 5, 47,
            math.comb(47, 5) * 19, 1.0, 50.0, "pari_mutuel_rollover",
            "Retired MUSL multi-state jackpot game (archived 2005-01-01 through retirement on 2017-10-28; 1,339 draws across 5/39+1/19 through May 11, 2013 and 5/47+1/19 from May 12, 2013). Historically famous as the primary target of the Eddie Tipton MUSL RNG rootkit rigging scandal (including the Dec 29, 2010 rigged $16.5M drawing).",
            f"{LC}/ok/hot-lotto|https://www.musl.com/",
            end_year=2017, status="retired", m=1, b=19, same_pool=False,
        ),

        # ==================== EXISTING US STATES: HIGH-VOLUME BRAND-NEW GAMES ====================
        # MICHIGAN
        _digits_game(
            "us_mi_daily_3", "us_michigan_lottery", "Michigan Daily 3", "Daily 3 (Michigan)",
            1977, "twice_daily", 3,
            "Michigan Lottery's iconic 3-digit daily numbers draw (Evening archived Sep 1, 1984 to present, 43 years; Midday added Dec 16, 1996; >25,110 draws).",
            f"{LC}/mi/daily-3-evening|{LC}/mi/daily-3-midday|https://www.michiganlottery.com",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_mi_daily_4", "us_michigan_lottery", "Michigan Daily 4", "Daily 4 (Michigan)",
            1981, "twice_daily", 4,
            "Michigan Lottery's 4-digit daily numbers draw (Evening archived Sep 1, 1984 to present, 43 years; Midday added Dec 16, 1996; >25,110 draws).",
            f"{LC}/mi/daily-4-evening|{LC}/mi/daily-4-midday|https://www.michiganlottery.com",
            mech="mechanical_air_mix",
        ),
        _g(
            "us_mi_keno", "us_michigan_lottery",
            "Michigan Keno!", "Keno! (Michigan)",
            "keno_style", "digital_rng", 1990, "daily", 22, 80,
            math.comb(80, 10) // math.comb(22, 10), 1.0, 55.0, "fixed_prize_table",
            "Michigan Lottery's distinctive daily 22/80 Keno draw (22 winning balls drawn from 1-80; player picks 10 numbers, matching 10 wins $250,000; archived 2001-2026, 9,184 draws).",
            f"{LC}/mi/keno|https://www.michiganlottery.com",
            rec_jp_local=250000.0, rec_jp_usd=250000.0,
        ),

        # WASHINGTON
        _digits_game(
            "us_wa_daily_game", "us_washington_lottery", "Washington Pick 3 (The Daily Game)", "Pick 3 / Daily Game",
            1984, "daily", 3,
            "Washington's Lottery daily 3-digit numbers draw (historically The Daily Game, now Pick 3) running continuously since Jan 18, 1984 (>15,200 draws across 43 years).",
            f"{LC}/wa/daily-game|https://www.walottery.com/",
        ),
        _g(
            "us_wa_daily_keno", "us_washington_lottery",
            "Washington Daily Keno", "Daily Keno (Washington)",
            "keno_style", "digital_rng", 1992, "daily", 20, 80,
            math.comb(80, 10) // math.comb(20, 10), 1.0, 55.0, "fixed_prize_table",
            "Washington's Lottery daily 20/80 Keno draw (20 balls drawn from 1-80; archived 2001-2026, 9,482 draws).",
            f"{LC}/wa/daily-keno|https://www.walottery.com/",
            rec_jp_local=100000.0, rec_jp_usd=100000.0,
        ),
        _cashpop_game(
            "us_wa_cash_pop", "us_washington_lottery", "Washington Cash Pop",
            2024, "daily",
            "Washington's Lottery daily 1/15 RNG draw game launched March 6, 2024 (>1,010 draws).",
            f"{LC}/wa/cash-pop|https://www.walottery.com/",
        ),

        # CONNECTICUT
        _digits_game(
            "us_ct_play_3", "us_connecticut_lottery", "Connecticut Play3", "Play3",
            1977, "twice_daily", 3,
            "Connecticut Lottery Corporation's twice-daily 3-digit numbers draw (Day & Night archived 1998-2026; >19,840 draws).",
            f"{LC}/ct/play3-day|{LC}/ct/play3-night|https://www.ctlottery.org/",
        ),
        _digits_game(
            "us_ct_play_4", "us_connecticut_lottery", "Connecticut Play4", "Play4",
            1980, "twice_daily", 4,
            "Connecticut Lottery Corporation's twice-daily 4-digit numbers draw (Day & Night archived 1998-2026; >19,840 draws).",
            f"{LC}/ct/play4-day|{LC}/ct/play4-night|https://www.ctlottery.org/",
        ),

        # DELAWARE
        _digits_game(
            "us_de_play_3", "us_delaware_lottery", "Delaware Play 3", "Play 3 (Delaware)",
            1978, "twice_daily", 3,
            "Delaware State Lottery twice-daily 3-digit numbers draw (Day & Night archived 1994-2026, 33 years; >22,280 draws).",
            f"{LC}/de/play-3-day|{LC}/de/play-3-night|https://www.delottery.com/",
        ),
        _digits_game(
            "us_de_play_4", "us_delaware_lottery", "Delaware Play 4", "Play 4 (Delaware)",
            1982, "twice_daily", 4,
            "Delaware State Lottery twice-daily 4-digit numbers draw (Day & Night archived 1994-2026, 33 years; >22,290 draws).",
            f"{LC}/de/play-4-day|{LC}/de/play-4-night|https://www.delottery.com/",
        ),
        _digits_game(
            "us_de_play_5", "us_delaware_lottery", "Delaware Play 5", "Play 5 (Delaware)",
            2024, "daily", 5,
            "Delaware State Lottery 5-digit numbers draw launched Sep 22, 2024 (Night session archived verbatim; upstream Day feed omitted due to 4-digit truncation).",
            f"{LC}/de/play-5|https://www.delottery.com/",
            mech="digital_rng",
        ),

        # KENTUCKY
        _digits_game(
            "us_ky_pick_3", "us_kentucky_lottery", "Kentucky Pick 3", "Pick 3 (Kentucky)",
            1989, "twice_daily", 3,
            "Kentucky Lottery twice-daily 3-digit numbers draw (Evening archived 1998-2026; Midday since March 24, 1999; >19,630 draws).",
            f"{LC}/ky/pick-3-evening|{LC}/ky/pick-3-midday|https://www.kylottery.com/",
        ),
        _digits_game(
            "us_ky_pick_4", "us_kentucky_lottery", "Kentucky Pick 4", "Pick 4 (Kentucky)",
            1991, "twice_daily", 4,
            "Kentucky Lottery twice-daily 4-digit numbers draw (Evening archived 1998-2026; Midday since March 24, 1999; >19,630 draws).",
            f"{LC}/ky/pick-4-evening|{LC}/ky/pick-4-midday|https://www.kylottery.com/",
        ),

        # LOUISIANA
        _digits_game(
            "us_la_pick_3", "us_louisiana_lottery", "Louisiana Pick 3", "Pick 3 (Louisiana)",
            1992, "daily", 3,
            "Louisiana Lottery Corporation's daily 3-digit draw running continuously since Aug 31, 1992 (>12,460 draws across 35 years).",
            f"{LC}/la/pick-3|https://louisianalottery.com/",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_la_pick_4", "us_louisiana_lottery", "Louisiana Pick 4", "Pick 4 (Louisiana)",
            1999, "daily", 4,
            "Louisiana Lottery Corporation's daily 4-digit draw running continuously since March 1, 1999 (>10,100 draws).",
            f"{LC}/la/pick-4|https://louisianalottery.com/",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_la_pick_5", "us_louisiana_lottery", "Louisiana Pick 5", "Pick 5 (Louisiana)",
            2021, "daily", 5,
            "Louisiana Lottery Corporation's daily 5-digit draw launched Aug 1, 2021 ($50,000 top prize; >1,950 draws).",
            f"{LC}/la/pick-5|https://louisianalottery.com/",
            mech="mechanical_air_mix",
        ),

        # MISSOURI
        _digits_game(
            "us_mo_pick_3", "us_missouri_lottery", "Missouri Pick 3", "Pick 3 (Missouri)",
            1986, "twice_daily", 3,
            "Missouri Lottery twice-daily 3-digit numbers draw (Evening archived 1998-2026; Midday since July 26, 2004; >18,570 draws).",
            f"{LC}/mo/pick-3-evening|{LC}/mo/pick-3-midday|https://www.molottery.com/",
        ),
        _digits_game(
            "us_mo_pick_4", "us_missouri_lottery", "Missouri Pick 4", "Pick 4 (Missouri)",
            1998, "twice_daily", 4,
            "Missouri Lottery twice-daily 4-digit numbers draw (Evening since Nov 9, 1998; Midday since July 26, 2004; >18,440 draws).",
            f"{LC}/mo/pick-4-evening|{LC}/mo/pick-4-midday|https://www.molottery.com/",
        ),

        # SOUTH CAROLINA
        _digits_game(
            "us_sc_pick_3", "us_south_carolina_lottery", "South Carolina Pick 3", "Pick 3 (South Carolina)",
            2002, "twice_daily", 3,
            "South Carolina Education Lottery twice-daily 3-digit numbers draw (Evening since March 7, 2002; Midday since July 1, 2003; >16,380 draws).",
            f"{LC}/sc/pick-3-evening|{LC}/sc/pick-3-midday|https://www.sceducationlottery.com/",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_sc_pick_4", "us_south_carolina_lottery", "South Carolina Pick 4", "Pick 4 (South Carolina)",
            2003, "twice_daily", 4,
            "South Carolina Education Lottery twice-daily 4-digit numbers draw (Evening since Jan 27, 2003; Midday since July 1, 2003; >16,050 draws).",
            f"{LC}/sc/pick-4-evening|{LC}/sc/pick-4-midday|https://www.sceducationlottery.com/",
            mech="mechanical_air_mix",
        ),

        # WISCONSIN
        _digits_game(
            "us_wi_pick_3", "us_wisconsin_lottery", "Wisconsin Pick 3", "Pick 3 (Wisconsin)",
            1992, "twice_daily", 3,
            "Wisconsin Lottery twice-daily 3-digit numbers draw (Evening since Sep 21, 1992, 35 years; Midday added June 14, 2020; >14,880 draws).",
            f"{LC}/wi/pick-3-evening|{LC}/wi/pick-3-midday|https://wilottery.com",
            mech="mechanical_air_mix",
        ),
        _digits_game(
            "us_wi_pick_4", "us_wisconsin_lottery", "Wisconsin Pick 4", "Pick 4 (Wisconsin)",
            1997, "twice_daily", 4,
            "Wisconsin Lottery twice-daily 4-digit numbers draw (Evening since Sep 15, 1997; Midday added June 14, 2020; >13,060 draws).",
            f"{LC}/wi/pick-4-evening|{LC}/wi/pick-4-midday|https://wilottery.com",
            mech="mechanical_air_mix",
        ),

        # OREGON
        _digits_game(
            "us_or_pick_4", "us_oregon_lottery", "Oregon Pick 4", "Pick 4 (Oregon)",
            2000, "four_times_daily", 4,
            "Oregon Lottery's high-frequency four-times-daily 4-digit draw (7PM launched April 24, 2000; 1PM/4PM/10PM added Feb 11, 2002; >36,960 draws).",
            f"{LC}/or/pick-4-1pm|{LC}/or/pick-4-4pm|{LC}/or/pick-4-7pm|{LC}/or/pick-4-10pm|https://www.oregonlottery.org",
            mech="digital_rng",
        ),

        # OHIO
        _digits_game(
            "us_oh_pick_5", "us_ohio_lottery", "Ohio Pick 5", "Pick 5 (Ohio)",
            2012, "twice_daily", 5,
            "Ohio Lottery twice-daily 5-digit numbers draw (Midday & Evening) running since Aug 12, 2012 ($50,000 straight top prize; >10,480 draws).",
            f"{LC}/oh/pick-5-evening|{LC}/oh/pick-5-midday|https://www.ohiolottery.com/",
            mech="mechanical_air_mix",
        ),

        # MARYLAND
        _digits_game(
            "us_md_pick_5", "us_maryland_lottery", "Maryland Pick 5", "Pick 5 (Maryland)",
            2022, "twice_daily", 5,
            "Maryland Lottery twice-daily 5-digit numbers draw (Midday & Evening) launched Feb 7, 2022 ($50,000 straight top prize; >3,550 draws).",
            f"{LC}/md/pick-5-evening|{LC}/md/pick-5-midday|https://www.mdlottery.com",
            mech="mechanical_air_mix",
        ),

        # GEORGIA
        _digits_game(
            "us_ga_georgia_five", "us_georgia_lottery", "Georgia Five", "Georgia Five",
            2010, "twice_daily", 5,
            "Georgia Lottery Corporation's twice-daily 5-digit numbers draw (Midday & Evening) launched Aug 1, 2010 ($10,000 top prize on $1 play; >11,960 draws).",
            f"{LC}/ga/georgia-five-evening|{LC}/ga/georgia-five-midday|https://www.galottery.com",
            top_prize=10000.0,
        ),

        # ARIZONA
        _digits_game(
            "us_az_pick_3", "us_arizona_lottery", "Arizona Pick 3", "Pick 3 (Arizona)",
            1998, "twice_daily", 3,
            "Arizona Lottery 3-digit numbers draw running since May 4, 1998 (Evening 1998-2026; Midday session added Aug 27, 2026; >9,400 draws).",
            f"{LC}/az/pick-3-evening|{LC}/az/pick-3-midday|https://www.arizonalottery.com/",
            mech="digital_rng",
        ),
        _digits_game(
            "us_az_pick_4", "us_arizona_lottery", "Arizona Pick 4", "Pick 4 (Arizona)",
            2026, "twice_daily", 4,
            "Arizona Lottery twice-daily 4-digit numbers draw launched Aug 27, 2026.",
            f"{LC}/az/pick-4-evening|{LC}/az/pick-4-midday|https://www.arizonalottery.com/",
            mech="digital_rng",
        ),

        # COLORADO
        _digits_game(
            "us_co_pick_3", "us_colorado_lottery", "Colorado Pick 3", "Pick 3 (Colorado)",
            2013, "twice_daily", 3,
            "Colorado Lottery twice-daily 3-digit numbers draw (Evening since April 28, 2013; Midday added Oct 30, 2016; >8,660 draws).",
            f"{LC}/co/pick-3|{LC}/co/pick-3-midday|https://www.coloradolottery.com/",
            mech="digital_rng",
        ),

        # INDIANA
        _g(
            "us_in_quick_draw", "us_indiana_lottery",
            "Indiana Quick Draw", "Quick Draw (Hoosier Lottery)",
            "keno_style", "digital_rng", 2009, "twice_daily", 20, 80,
            math.comb(80, 10) // math.comb(20, 10), 1.0, 55.0, "fixed_prize_table",
            "Hoosier Lottery twice-daily 20/80 Keno-style draw (Evening since March 1, 2009; Midday added Feb 24, 2014; optional Bullseye ball highlighted from within the 20 drawn numbers starting Jan 2017 recorded in extra_label; >11,140 draws).",
            f"{LC}/in/quick-draw-evening|{LC}/in/quick-draw-midday|https://hoosierlottery.com/",
            rec_jp_local=300000.0, rec_jp_usd=300000.0,
        ),

        # FLORIDA
        _cashpop_game(
            "us_fl_cash_pop", "us_florida_lottery", "Florida Cash Pop",
            2021, "five_times_daily",
            "Florida Lottery five-times-daily 1/15 RNG draw game launched Feb 10, 2021 (Morning, Matinee, Afternoon, Evening, Late Night; >9,060 draws).",
            f"{LC}/fl/cash-pop-morning|{LC}/fl/cash-pop-evening|https://www.flalottery.com/",
        ),

        # NORTH CAROLINA
        _cashpop_game(
            "us_nc_cash_pop", "us_north_carolina_lottery", "North Carolina Cash Pop",
            2024, "five_times_daily",
            "North Carolina Education Lottery five-times-daily 1/15 RNG draw game launched Nov 17, 2024 (Morning Buzz, Lunch Rush, Clock Out Cash, Primetime Pop, Midnight Money; >3,810 draws).",
            f"{LC}/nc/cash-pop-morning-buzz|{LC}/nc/cash-pop-primetime-pop|https://nclottery.com/",
        ),
    ]


def build_us_w4_regimes() -> list[dict[str, Any]]:
    regs: list[dict[str, Any]] = [
        # --- MATRIX, BONUS, KENO, CASH POP (ALL EMPIRICALLY VERIFIED!) ---
        # AR
        _r("us_ar_natural_state_jackpot_r01", "us_ar_natural_state_jackpot", "2012-08-27", "",
           5, 39, 1, 39, math.comb(39, 5), 1.0, "Unbroken 5/39 matrix since launch (daily draws from 2025).", f"{LC}/ar/natural-state-jackpot"),
        _r("us_ar_lotto_r01", "us_ar_lotto", "2022-09-21", "",
           6, 40, 1, 40, math.comb(40, 6), 2.0, "6/40 + 1 same-pool Bonus Number (Wed/Sat).", f"{LC}/ar/lotto",
           m=1, b=40, same_pool=True, b_min=1, b_max=40),

        # ID
        _r("us_id_idaho_cash_r01", "us_id_idaho_cash", "2017-03-08", "",
           5, 45, 1, 45, math.comb(45, 5), 1.0, "Unbroken 5/45 matrix since launch (daily draws from 2021).", f"{LC}/id/idaho-cash"),
        _r("us_id_weekly_grand_r01", "us_id_weekly_grand", "2011-08-20", "2024-06-21",
           5, 32, 1, 32, math.comb(32, 5), 2.0, "5/32 annuity draw ($1,000/wk for 1 year) until retirement June 21, 2024.", f"{LC}/id/weekly-grand"),
        _r("us_id_5_star_draw_r01", "us_id_5_star_draw", "2019-10-01", "2025-04-04",
           5, 45, 1, 45, math.comb(45, 5), 5.0, "5/45 $5 Tue/Fri draw until retirement April 4, 2025.", f"{LC}/id/5-star-draw"),

        # KS
        _r("us_ks_super_kansas_cash_r01", "us_ks_super_kansas_cash", "2002-02-18", "",
           5, 32, 1, 32, math.comb(32, 5) * 25, 1.0, "Unbroken 5/32 + 1/25 independent Cash Ball matrix (Mon/Wed/Sat).", f"{LC}/ks/super-cash",
           m=1, b=25, same_pool=False, b_min=1, b_max=25),

        # ME Cash Pop
        _r("us_me_cash_pop_r01", "us_me_cash_pop", "2024-06-02", "",
           1, 15, 1, 15, 15, 1.0, "5x daily 1/15 RNG draw.", f"{LC}/me/cash-pop-early-bird"),

        # MS
        _r("us_ms_match_5_r01", "us_ms_match_5", "2021-04-29", "",
           5, 35, 1, 35, math.comb(35, 5), 2.0, "Unbroken 5/35 matrix since launch.", f"{LC}/ms/match-5"),
        _r("us_ms_cash_pop_r01", "us_ms_cash_pop", "2022-11-20", "",
           1, 15, 1, 15, 15, 1.0, "2x daily 1/15 RNG draw.", f"{LC}/ms/cash-pop-midday"),

        # MT (MULTI-REGIME!)
        _r("us_mt_montana_cash_r01", "us_mt_montana_cash", "1998-11-21", "2014-05-13",
           5, 37, 1, 37, math.comb(37, 5), 1.0, "Original 5/37 Montana Cash matrix through May 10, 2014 draw.", f"{LC}/mt/montana-cash"),
        _r("us_mt_montana_cash_r02", "us_mt_montana_cash", "2014-05-14", "",
           5, 45, 1, 45, math.comb(45, 5), 1.0, "Matrix expanded from 5/37 to 5/45 effective May 14, 2014.", f"{LC}/mt/montana-cash"),
        _r("us_mt_big_sky_bonus_r01", "us_mt_big_sky_bonus", "2016-04-03", "2021-04-24",
           4, 28, 1, 28, math.comb(28, 4) * 17, 2.0, "Initial 4/28 + 1/17 separate Bonus Ball regime.", f"{LC}/mt/big-sky-bonus",
           m=1, b=17, same_pool=False, b_min=1, b_max=17),
        _r("us_mt_big_sky_bonus_r02", "us_mt_big_sky_bonus", "2021-04-25", "",
           4, 31, 1, 31, math.comb(31, 4) * 16, 2.0, "Matrix revised to 4/31 + 1/16 separate Bonus Ball effective April 25, 2021.", f"{LC}/mt/big-sky-bonus",
           m=1, b=16, same_pool=False, b_min=1, b_max=16),

        # NE (MULTI-REGIME!)
        _r("us_ne_pick_5_r01", "us_ne_pick_5", "2001-01-01", "2023-08-12",
           5, 38, 1, 38, math.comb(38, 5), 1.0, "Classic 5/38 Nebraska Pick 5 matrix through Aug 12, 2023.", f"{LC}/ne/pick-5"),
        _r("us_ne_pick_5_r02", "us_ne_pick_5", "2023-08-13", "",
           5, 40, 1, 40, math.comb(40, 5), 1.0, "Matrix expanded from 5/38 to 5/40 effective Aug 13, 2023.", f"{LC}/ne/pick-5"),

        # NH Tri-State Megabucks
        _r("us_tristate_megabucks_r01", "us_tristate_megabucks", "2009-07-29", "",
           5, 41, 1, 41, math.comb(41, 5) * 6, 2.0, "Megabucks Plus 5/41 + 1/6 separate Megaball matrix (expanded Mon/Wed/Sat in 2024).", f"{LC}/nh/tri-state-megabucks-plus",
           m=1, b=6, same_pool=False, b_min=1, b_max=6),

        # NM Roadrunner Cash (3 EMPIRICALLY VERIFIED REGIMES!)
        _r("us_nm_roadrunner_cash_r01", "us_nm_roadrunner_cash", "1998-02-10", "2003-10-25",
           5, 31, 1, 31, math.comb(31, 5), 1.0, "Initial 5/31 Roadrunner Cash matrix.", f"{LC}/nm/road-runner-cash"),
        _r("us_nm_roadrunner_cash_r02", "us_nm_roadrunner_cash", "2003-10-26", "2009-10-03",
           5, 34, 1, 34, math.comb(34, 5), 1.0, "Expanded from 5/31 to 5/34 effective late Oct 2003.", f"{LC}/nm/road-runner-cash"),
        _r("us_nm_roadrunner_cash_r03", "us_nm_roadrunner_cash", "2009-10-04", "",
           5, 37, 1, 37, math.comb(37, 5), 1.0, "Expanded from 5/34 to 5/37 effective Oct 4, 2009.", f"{LC}/nm/road-runner-cash"),

        # ND 2by2
        _r("us_2by2_r01", "us_2by2", "2002-06-03", "",
           2, 26, 1, 26, math.comb(26, 2) * math.comb(26, 2), 1.0,
           "Unbroken 2/26 Red (main) + 2/26 independent White (bonus) dual-pool matrix (1 in 105,625 top prize).", f"{LC}/nd/2by2",
           m=2, b=26, same_pool=False, b_min=1, b_max=26),

        # OK
        _r("us_ok_cash_5_r01", "us_ok_cash_5", "2006-09-05", "",
           5, 36, 1, 36, math.comb(36, 5), 1.0, "Unbroken 5/36 Oklahoma Cash 5 matrix since launch.", f"{LC}/ok/cash-5"),

        # RI Wild Money (MULTI-REGIME!)
        _r("us_ri_wild_money_r01", "us_ri_wild_money", "2002-01-22", "2020-07-13",
           5, 35, 1, 35, math.comb(35, 5), 1.0, "Tue/Thu/Sat 5/35 + 1 same-pool Extra ball through July 11, 2020 draw.", f"{LC}/ri/wild-money",
           m=1, b=35, same_pool=True, b_min=1, b_max=35),
        _r("us_ri_wild_money_r02", "us_ri_wild_money", "2020-07-14", "",
           5, 38, 1, 38, math.comb(38, 5), 1.0, "Expanded to daily 5/38 + 1 same-pool Extra ball effective July 14, 2020.", f"{LC}/ri/wild-money",
           m=1, b=38, same_pool=True, b_min=1, b_max=38),

        # SD
        _r("us_sd_dakota_cash_r01", "us_sd_dakota_cash", "1998-07-04", "",
           5, 35, 1, 35, math.comb(35, 5), 1.0, "Unbroken Wed/Sat 5/35 Dakota Cash matrix.", f"{LC}/sd/dakota-cash"),

        # TN
        _r("us_tn_tennessee_cash_r01", "us_tn_tennessee_cash", "2010-10-04", "",
           5, 35, 1, 35, math.comb(35, 5) * 5, 1.0, "Unbroken Mon/Wed/Fri 5/35 + 1/5 Cash Ball matrix.", f"{LC}/tn/tennessee-cash",
           m=1, b=5, same_pool=False, b_min=1, b_max=5),
        _r("us_tn_daily_tennessee_jackpot_r01", "us_tn_daily_tennessee_jackpot", "2023-01-18", "",
           5, 38, 1, 38, math.comb(38, 5), 1.0, "Unbroken daily 5/38 matrix since launch.", f"{LC}/tn/daily-tennessee-jackpot"),

        # VT Tri-State Gimme 5
        _r("us_tristate_gimme_5_r01", "us_tristate_gimme_5", "2013-05-15", "",
           5, 39, 1, 39, math.comb(39, 5), 1.0, "Unbroken 5/39 matrix since launch (Mon-Fri from Aug 2020).", f"{LC}/vt/gimme-5"),

        # WV Cash 25
        _r("us_wv_cash_25_r01", "us_wv_cash_25", "2001-01-01", "",
           6, 25, 1, 25, math.comb(25, 6), 1.0, "Unbroken Mon/Tue/Thu/Fri 6/25 matrix.", f"{LC}/wv/cash-25"),

        # WY Cowboy Draw
        _r("us_wy_cowboy_draw_r01", "us_wy_cowboy_draw", "2015-04-16", "",
           5, 45, 1, 45, math.comb(45, 5), 5.0, "Unbroken Mon/Thu 5/45 matrix since launch ($5 = 2 plays).", f"{LC}/wy/cowboy-draw"),

        # MUSL
        _r("us_lotto_america_r01", "us_lotto_america", "2017-11-15", "",
           5, 52, 1, 52, math.comb(52, 5) * 10, 1.0, "Unbroken 5/52 + 1/10 Star Ball matrix since launch.", f"{LC}/ks/lotto-america",
           m=1, b=10, same_pool=False, b_min=1, b_max=10),
        _r("us_hot_lotto_r01", "us_hot_lotto", "2005-01-01", "2013-05-11",
           5, 39, 1, 39, math.comb(39, 5) * 19, 1.0, "MUSL Hot Lotto 5/39 + 1/19 Hot Ball regime (encompasses Dec 29, 2010 Eddie Tipton rigged drawing).", f"{LC}/ok/hot-lotto",
           m=1, b=19, same_pool=False, b_min=1, b_max=19),
        _r("us_hot_lotto_r02", "us_hot_lotto", "2013-05-12", "2017-10-28",
           5, 47, 1, 47, math.comb(47, 5) * 19, 1.0, "MUSL Hot Lotto expanded to 5/47 + 1/19 Hot Ball effective May 12, 2013 through retirement Oct 28, 2017.", f"{LC}/ok/hot-lotto",
           m=1, b=19, same_pool=False, b_min=1, b_max=19),

        # Keno & Cash Pop in Existing States
        _r("us_mi_keno_r01", "us_mi_keno", "2001-01-01", "",
           22, 80, 1, 80, math.comb(80, 10) // math.comb(22, 10), 1.0, "Unbroken 22/80 daily Michigan Keno! draw.", f"{LC}/mi/keno"),
        _r("us_wa_daily_keno_r01", "us_wa_daily_keno", "2001-01-01", "",
           20, 80, 1, 80, math.comb(80, 10) // math.comb(20, 10), 1.0, "Unbroken 20/80 Washington Daily Keno draw.", f"{LC}/wa/daily-keno"),
        _r("us_wa_cash_pop_r01", "us_wa_cash_pop", "2024-03-06", "",
           1, 15, 1, 15, 15, 1.0, "Daily 1/15 RNG draw.", f"{LC}/wa/cash-pop"),
        _r("us_in_quick_draw_r01", "us_in_quick_draw", "2009-03-01", "",
           20, 80, 1, 80, math.comb(80, 10) // math.comb(20, 10), 1.0, "Unbroken 20/80 Indiana Quick Draw (Evening 2009+, Midday 2014+, Bullseye highlight in extra_label from Jan 2017).", f"{LC}/in/quick-draw-evening"),
        _r("us_fl_cash_pop_r01", "us_fl_cash_pop", "2021-02-10", "",
           1, 15, 1, 15, 15, 1.0, "5x daily 1/15 RNG draw.", f"{LC}/fl/cash-pop-morning"),
        _r("us_nc_cash_pop_r01", "us_nc_cash_pop", "2024-11-17", "",
           1, 15, 1, 15, 15, 1.0, "5x daily 1/15 RNG draw.", f"{LC}/nc/cash-pop-morning-buzz"),
    ]

    # --- DIGITS GAMES (SINGLE UNBROKEN 0-9 REGIMES, ALL EMPIRICALLY VERIFIED!) ---
    digit_regimes: list[tuple[str, str, str, int, str]] = [
        ("us_ar_cash_3", "2009-12-14", "", 3, f"{LC}/ar/cash-3-evening"),
        ("us_ar_cash_4", "2010-07-12", "", 4, f"{LC}/ar/cash-4-evening"),
        ("us_dc_dc_2", "2018-10-11", "2026-02-21", 2, f"{LC}/dc/dc-2-evening"),
        ("us_dc_dc_3", "1983-08-22", "", 3, f"{LC}/dc/dc-3-evening"),
        ("us_dc_dc_4", "1985-03-25", "", 4, f"{LC}/dc/dc-4-evening"),
        ("us_dc_dc_5", "2009-07-19", "", 5, f"{LC}/dc/dc-5-evening"),
        ("us_id_pick_3", "2001-01-01", "", 3, f"{LC}/id/pick-3-night"),
        ("us_id_pick_4", "2021-01-10", "", 4, f"{LC}/id/pick-4-night"),
        ("us_ia_pick_3", "1998-07-13", "", 3, f"{LC}/ia/pick-3-evening"),
        ("us_ia_pick_4", "2003-09-21", "", 4, f"{LC}/ia/pick-4-evening"),
        ("us_ks_pick_3", "1998-07-03", "", 3, f"{LC}/ks/pick-3-evening"),
        ("us_ms_cash_3", "2021-01-01", "", 3, f"{LC}/ms/cash-3-evening"),
        ("us_ms_cash_4", "2022-01-10", "", 4, f"{LC}/ms/cash-4-evening"),
        ("us_ne_pick_3", "2005-05-23", "", 3, f"{LC}/ne/pick-3"),
        ("us_ne_pick_4", "2026-08-27", "", 4, f"{LC}/ne/pick-4"),
        ("us_tristate_pick_3", "1985-10-12", "", 3, f"{LC}/nh/tri-state-pick-3-evening"),
        ("us_tristate_pick_4", "1985-10-12", "", 4, f"{LC}/nh/tri-state-pick-4-evening"),
        ("us_nm_pick_3", "2000-09-25", "", 3, f"{LC}/nm/pick-3-plus-evening"),
        ("us_nm_pick_4", "2019-02-03", "", 4, f"{LC}/nm/pick-4-plus-evening"),
        ("us_ok_pick_3", "2005-11-10", "", 3, f"{LC}/ok/pick-3"),
        ("us_ri_numbers", "2001-01-02", "", 4, f"{LC}/ri/numbers-game-evening"),
        ("us_tn_cash_3", "2004-03-01", "", 3, f"{LC}/tn/cash-3-evening"),
        ("us_tn_cash_4", "2005-04-18", "", 4, f"{LC}/tn/cash-4-evening"),
        ("us_wv_daily_3", "2001-01-01", "", 3, f"{LC}/wv/daily-3"),
        ("us_wv_daily_4", "2001-01-01", "", 4, f"{LC}/wv/daily-4"),
        # Existing states
        ("us_mi_daily_3", "1984-09-01", "", 3, f"{LC}/mi/daily-3-evening"),
        ("us_mi_daily_4", "1984-09-01", "", 4, f"{LC}/mi/daily-4-evening"),
        ("us_wa_daily_game", "1984-01-18", "", 3, f"{LC}/wa/daily-game"),
        ("us_ct_play_3", "1998-07-03", "", 3, f"{LC}/ct/play3-night"),
        ("us_ct_play_4", "1998-07-03", "", 4, f"{LC}/ct/play4-night"),
        ("us_de_play_3", "1994-01-01", "", 3, f"{LC}/de/play-3-night"),
        ("us_de_play_4", "1994-01-01", "", 4, f"{LC}/de/play-4-night"),
        ("us_de_play_5", "2024-09-22", "", 5, f"{LC}/de/play-5"),
        ("us_ky_pick_3", "1998-07-04", "", 3, f"{LC}/ky/pick-3-evening"),
        ("us_ky_pick_4", "1998-07-04", "", 4, f"{LC}/ky/pick-4-evening"),
        ("us_la_pick_3", "1992-08-31", "", 3, f"{LC}/la/pick-3"),
        ("us_la_pick_4", "1999-03-01", "", 4, f"{LC}/la/pick-4"),
        ("us_la_pick_5", "2021-08-01", "", 5, f"{LC}/la/pick-5"),
        ("us_mo_pick_3", "1998-07-04", "", 3, f"{LC}/mo/pick-3-evening"),
        ("us_mo_pick_4", "1998-11-09", "", 4, f"{LC}/mo/pick-4-evening"),
        ("us_sc_pick_3", "2002-03-07", "", 3, f"{LC}/sc/pick-3-evening"),
        ("us_sc_pick_4", "2003-01-27", "", 4, f"{LC}/sc/pick-4-evening"),
        ("us_wi_pick_3", "1992-09-21", "", 3, f"{LC}/wi/pick-3-evening"),
        ("us_wi_pick_4", "1997-09-15", "", 4, f"{LC}/wi/pick-4-evening"),
        ("us_or_pick_4", "2000-04-24", "", 4, f"{LC}/or/pick-4-7pm"),
        ("us_oh_pick_5", "2012-08-12", "", 5, f"{LC}/oh/pick-5-evening"),
        ("us_md_pick_5", "2022-02-07", "", 5, f"{LC}/md/pick-5-evening"),
        ("us_ga_georgia_five", "2010-08-01", "", 5, f"{LC}/ga/georgia-five-evening"),
        ("us_az_pick_3", "1998-05-04", "", 3, f"{LC}/az/pick-3-evening"),
        ("us_az_pick_4", "2026-08-27", "", 4, f"{LC}/az/pick-4-evening"),
        ("us_co_pick_3", "2013-04-28", "", 3, f"{LC}/co/pick-3"),
    ]
    for gid, eff_from, eff_to, k, url in digit_regimes:
        space = 10**k
        regs.append(
            _r(
                f"{gid}_r01", gid, eff_from, eff_to,
                k, 10, 0, 9, space, 1.0,
                f"Unbroken {k}-digit (0-9 with replacement) numbers regime.",
                url, ticket_space=space,
            )
        )
    return regs
