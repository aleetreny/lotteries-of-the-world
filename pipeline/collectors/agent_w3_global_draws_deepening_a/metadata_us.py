"""Canonical games and empirically verified game_rule_regimes metadata for
46 new US state lottery games across 18 US states (including 12 brand-new states!).
"""

from __future__ import annotations

import math
from typing import Any

from pipeline.collectors.agent_w3_global_draws_deepening_a.metadata_ca_tx_latam import _g, _r


def build_us_lc_games() -> list[dict[str, Any]]:
    lc = "https://www.lotterycorner.com"
    return [
        # --- PENNSYLVANIA ---
        _g(
            "us_pa_pick_4", "us_pennsylvania_lottery", "US", "Pennsylvania Pick 4 (Big 4)", "Pick 4",
            "digits_draw", "mechanical_air_mix", 1980, "twice_daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Pennsylvania Lottery's iconic 4-digit numbers game (formerly Big 4), launched Nov 22, 1980 (Evening) with Midday added Feb 11, 2003 (>23,700 draws across 46+ years).",
            f"{lc}/pa/pick-4-evening|{lc}/pa/pick-4-midday|https://www.palottery.state.pa.us/",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),
        _g(
            "us_pa_treasure_hunt", "us_pennsylvania_lottery", "US", "Pennsylvania Treasure Hunt", "Treasure Hunt",
            "matrix_draw", "mechanical_air_mix", 2007, "daily", 5, 30, math.comb(30, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Daily midday Pennsylvania 5/30 matrix draw launched May 8, 2007 (1 in 142,506 top-prize odds; >7,160 draws in unbroken 5/30 regime).",
            f"{lc}/pa/treasure-hunt|https://www.palottery.state.pa.us/",
        ),
        _g(
            "us_pa_pick_5", "us_pennsylvania_lottery", "US", "Pennsylvania Pick 5 (Quinto)", "Pick 5",
            "digits_draw", "mechanical_air_mix", 2008, "twice_daily", 5, 10, 100000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Pennsylvania Lottery twice-daily 5-digit draw (formerly Quinto), launched Aug 26, 2008 ($50,000 straight top prize; >13,380 draws).",
            f"{lc}/pa/pick-5-evening|{lc}/pa/pick-5-midday|https://www.palottery.state.pa.us/",
            ticket_space=100000, rec_jp_local=50000.0, rec_jp_usd=50000.0,
        ),
        _g(
            "us_pa_pick_2", "us_pennsylvania_lottery", "US", "Pennsylvania Pick 2", "Pick 2",
            "digits_draw", "mechanical_air_mix", 2015, "twice_daily", 2, 10, 100, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Pennsylvania Lottery twice-daily 2-digit numbers game (00-99) launched Jan 27, 2015.",
            f"{lc}/pa/pick-2-evening|{lc}/pa/pick-2-midday|https://www.palottery.state.pa.us/",
            ticket_space=100, rec_jp_local=50.0, rec_jp_usd=50.0,
        ),

        # --- CALIFORNIA ---
        _g(
            "us_ca_daily_3", "us_california_lottery", "US", "California Daily 3", "Daily 3",
            "digits_draw", "mechanical_air_mix", 1992, "twice_daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "California State Lottery's flagship 3-digit daily numbers game (000-999) launched April 13, 1992 (Evening) with Midday added Nov 4, 2002 (>21,480 draws; pari-mutuel payouts by CA statute).",
            f"{lc}/ca/daily-3-evening|{lc}/ca/daily-3-midday|https://www.calottery.com/",
            ticket_space=1000,
        ),
        _g(
            "us_ca_daily_4", "us_california_lottery", "US", "California Daily 4", "Daily 4",
            "digits_draw", "mechanical_air_mix", 2008, "daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "California State Lottery daily evening 4-digit numbers draw (0000-9999) launched May 19, 2008 (>6,780 draws; pari-mutuel payouts).",
            f"{lc}/ca/daily-4|https://www.calottery.com/",
            ticket_space=10000,
        ),

        # --- GEORGIA ---
        _g(
            "us_ga_cash_3", "us_georgia_lottery", "US", "Georgia Cash 3", "Cash 3",
            "digits_draw", "mixed_historical", 1993, "thrice_daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Georgia Lottery Corporation's signature 3-digit numbers game launched Aug 10, 1993 (Evening), expanded to Midday (Jan 1998) and Night (Feb 2017) (>25,760 draws).",
            f"{lc}/ga/cash-3-evening|{lc}/ga/cash-3-midday|{lc}/ga/cash-3-night|https://www.galottery.com",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),
        _g(
            "us_ga_cash_4", "us_georgia_lottery", "US", "Georgia Cash 4", "Cash 4",
            "digits_draw", "mixed_historical", 1997, "thrice_daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Georgia Lottery Corporation's 4-digit numbers game launched April 6, 1997 (Evening) across Midday, Evening, and Night sessions (>29,350 draws).",
            f"{lc}/ga/cash-4-evening|{lc}/ga/cash-4-midday|{lc}/ga/cash-4-night|https://www.galottery.com",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),
        _g(
            "us_ga_jumbo_bucks_lotto", "us_georgia_lottery", "US", "Georgia Jumbo Bucks Lotto", "Jumbo Bucks Lotto",
            "matrix_draw", "digital_rng", 2015, "twice_weekly", 6, 47, math.comb(47, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Retired Georgia state 6/47 jackpot game (1 in 10,737,573) operating Mon/Thu from Feb 23, 2015 through Nov 14, 2024 (1,015 verified draws).",
            f"{lc}/ga/jumbo-bucks-lotto|https://www.galottery.com",
            end_year=2024, status="retired",
        ),

        # --- MARYLAND (NEW STATE) ---
        _g(
            "us_md_multi_match", "us_maryland_lottery", "US", "Maryland Multi-Match", "Multi-Match",
            "matrix_draw", "mechanical_air_mix", 2006, "twice_weekly", 6, 43, math.comb(43, 6), 2.0, "USD", 2.0, 50.0,
            "pari_mutuel_rollover",
            "Maryland Lottery's flagship in-state jackpot game launched Feb 4, 2006 (Mon/Thu 6/43; single-line odds 1 in 6,096,454; $2 play yields 3 lines = 1 in 2,032,151).",
            f"{lc}/md/multi-match|https://www.mdlottery.com",
        ),
        _g(
            "us_md_bonus_match_5", "us_maryland_lottery", "US", "Maryland Bonus Match 5", "Bonus Match 5",
            "matrix_draw", "mechanical_air_mix", 2002, "daily", 5, 39, math.comb(39, 5), 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Maryland Lottery's daily 5/39 draw game launched Feb 4, 2002 ($50,000 top prize, 1 in 575,757; >9,080 draws; primary 5/39 winning balls archived).",
            f"{lc}/md/bonus-match-5|https://www.mdlottery.com",
            rec_jp_local=50000.0, rec_jp_usd=50000.0,
        ),
        _g(
            "us_md_pick_3", "us_maryland_lottery", "US", "Maryland Pick 3", "Pick 3 (Maryland)",
            "digits_draw", "mechanical_air_mix", 1976, "daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "One of America's oldest continuous state daily numbers games: Maryland Pick 3 Evening launched July 29, 1976 (>17,660 draws across 51 years).",
            f"{lc}/md/pick-3-evening|https://www.mdlottery.com",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),
        _g(
            "us_md_pick_4", "us_maryland_lottery", "US", "Maryland Pick 4", "Pick 4 (Maryland)",
            "digits_draw", "mechanical_air_mix", 1983, "daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Maryland Lottery evening 4-digit numbers draw running continuously since April 8, 1983 (>15,450 draws across 44 years).",
            f"{lc}/md/pick-4-evening|https://www.mdlottery.com",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),

        # --- INDIANA (NEW STATE) ---
        _g(
            "us_in_hoosier_lotto", "us_indiana_lottery", "US", "Indiana Hoosier Lotto", "Hoosier Lotto",
            "matrix_draw", "mixed_historical", 1994, "twice_weekly", 6, 46, math.comb(46, 6), 2.0, "USD", 2.0, 50.0,
            "pari_mutuel_rollover",
            "Hoosier Lottery's flagship in-state jackpot game launched Sep 24, 1994: ran 6/48 (1994-2016) before trimming to 6/46 on April 9, 2016 (1 in 9,366,819).",
            f"{lc}/in/lotto|https://hoosierlottery.com/",
        ),
        _g(
            "us_in_cash_5", "us_indiana_lottery", "US", "Indiana Cash 5 (CA$H 5)", "CA$H 5",
            "matrix_draw", "digital_rng", 2012, "daily", 5, 45, math.comb(45, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Hoosier Lottery daily 5-ball jackpot draw launched Nov 4, 2012 across three empirically verified pool expansions: 5/39 (2012-2014), 5/41 (2014-2017), and 5/45 (June 18, 2017+).",
            f"{lc}/in/cash-5|https://hoosierlottery.com/",
        ),
        _g(
            "us_in_daily_3", "us_indiana_lottery", "US", "Indiana Daily 3", "Daily 3 (Hoosier Lottery)",
            "digits_draw", "mixed_historical", 1990, "daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Hoosier Lottery evening 3-digit daily draw running continuously since July 2, 1990 (>13,310 draws across 37 years).",
            f"{lc}/in/daily3-evening|https://hoosierlottery.com/",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),
        _g(
            "us_in_daily_4", "us_indiana_lottery", "US", "Indiana Daily 4", "Daily 4 (Hoosier Lottery)",
            "digits_draw", "mixed_historical", 1990, "daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Hoosier Lottery evening 4-digit daily draw running continuously since July 2, 1990 (>13,310 draws across 37 years).",
            f"{lc}/in/daily4-evening|https://hoosierlottery.com/",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),

        # --- MISSOURI (NEW STATE) ---
        _g(
            "us_mo_lotto", "us_missouri_lottery", "US", "Missouri Lotto", "Lotto (Missouri)",
            "matrix_draw", "mixed_historical", 1986, "twice_weekly", 6, 44, math.comb(44, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Missouri Lottery's classic in-state 6/44 jackpot game (1 in 7,059,052; archived 1998-01-03 through its retirement on Oct 18, 2025 when replaced by MO Millions).",
            f"{lc}/mo/lotto|https://www.molottery.com/",
            end_year=2025, status="retired",
        ),
        _g(
            "us_mo_show_me_cash", "us_missouri_lottery", "US", "Missouri Show Me Cash", "Show Me Cash",
            "matrix_draw", "digital_rng", 2008, "daily", 5, 39, math.comb(39, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Missouri Lottery's daily 5/39 rolling jackpot game launched Sep 8, 2008 (1 in 575,757; >6,670 draws in unbroken single regime).",
            f"{lc}/mo/show-me-cash|https://www.molottery.com/",
        ),

        # --- OREGON (NEW STATE) ---
        _g(
            "us_or_megabucks", "us_oregon_lottery", "US", "Oregon's Game Megabucks", "Megabucks (Oregon)",
            "matrix_draw", "mixed_historical", 1985, "three_times_weekly", 6, 48, math.comb(48, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Oregon Lottery's iconic flagship jackpot game launched in 1985 (Mon/Wed/Sat). Archived 1998-2026 across 6/44 (through June 4, 2001) and 6/48 (June 6, 2001+, 1 in 12,271,512).",
            f"{lc}/or/mega-bucks|https://www.oregonlottery.org",
        ),
        _g(
            "us_or_win_for_life", "us_oregon_lottery", "US", "Oregon Win for Life", "Win for Life",
            "annuity_matrix", "digital_rng", 2000, "three_times_weekly", 4, 77, math.comb(77, 4), 2.0, "USD", 2.0, 55.0,
            "guaranteed_annuity",
            "Distinctive Oregon Lottery 4/77 annuity matrix game (1 in 1,353,275; $1,000/week for life) running Mon/Wed/Sat since 2000 (>4,040 draws archived 2001-2026).",
            f"{lc}/or/win-for-life|https://www.oregonlottery.org",
            rec_jp_local=1040000.0, rec_jp_usd=1040000.0,
        ),

        # --- WISCONSIN (NEW STATE) ---
        _g(
            "us_wi_megabucks", "us_wisconsin_lottery", "US", "Wisconsin Megabucks", "Megabucks (Wisconsin)",
            "matrix_draw", "mechanical_air_mix", 1992, "twice_weekly", 6, 49, math.comb(49, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Wisconsin Lottery's flagship Wed/Sat 6/49 jackpot game running in an unbroken single 6/49 matrix since June 20, 1992 (3,601 draws across 35 years).",
            f"{lc}/wi/megabucks|https://wilottery.com",
        ),
        _g(
            "us_wi_badger_5", "us_wisconsin_lottery", "US", "Wisconsin Badger 5", "Badger 5",
            "matrix_draw", "mechanical_air_mix", 2003, "daily", 5, 31, math.comb(31, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Wisconsin Lottery's daily 5/31 rolling jackpot game running continuously in an unbroken 5/31 matrix since Feb 17, 2003 (1 in 169,911; 8,707 draws).",
            f"{lc}/wi/badger-5|https://wilottery.com",
        ),
        _g(
            "us_wi_supercash", "us_wisconsin_lottery", "US", "Wisconsin SuperCash!", "SuperCash!",
            "matrix_draw", "mechanical_air_mix", 1991, "daily", 6, 39, math.comb(39, 6), 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Wisconsin Lottery's daily 6-ball game ($350,000 fixed top prize) running continuously since Feb 4, 1991 (>13,100 draws): 6/36 (1991-2005) -> 6/39 (Oct 23, 2005+).",
            f"{lc}/wi/super-cash|https://wilottery.com",
            rec_jp_local=350000.0, rec_jp_usd=350000.0,
        ),
        _g(
            "us_wi_all_or_nothing", "us_wisconsin_lottery", "US", "Wisconsin All or Nothing", "All or Nothing (Wisconsin)",
            "matrix_draw", "digital_rng", 2019, "twice_daily", 11, 22, math.comb(22, 11) // 2, 2.0, "USD", 2.0, 55.0,
            "fixed_prize_table",
            "Symmetric combinatorial Wisconsin Lottery game launched April 7, 2019 (Midday added June 2020): 11 balls drawn from 1-22; match all 11 OR 0 of 11 wins $100,000 (1 in 352,716).",
            f"{lc}/wi/all-or-nothing-evening|{lc}/wi/all-or-nothing-midday|https://wilottery.com",
            rec_jp_local=100000.0, rec_jp_usd=100000.0,
        ),

        # --- MINNESOTA (NEW STATE) ---
        _g(
            "us_mn_gopher_5", "us_minnesota_lottery", "US", "Minnesota Gopher 5", "Gopher 5",
            "matrix_draw", "digital_rng", 1991, "three_times_weekly", 5, 47, math.comb(47, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Minnesota Lottery's signature Mon/Wed/Fri 5/47 rolling jackpot game (1 in 1,533,939; archived Sep 2005 to present, 3,168 draws).",
            f"{lc}/mn/gopher-5|https://www.mnlottery.com",
        ),
        _g(
            "us_mn_northstar_cash", "us_minnesota_lottery", "US", "Minnesota Northstar Cash / North 5", "North 5 (formerly Northstar Cash)",
            "matrix_draw", "digital_rng", 2001, "daily", 5, 34, math.comb(34, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Minnesota Lottery's daily 5-ball jackpot draw: ran 5/31 as Northstar Cash (archived 2003-10-07 through 2025-01-07) before expanding to 5/34 and rebranding as North 5 on Jan 8, 2025.",
            f"{lc}/mn/north-5|https://www.mnlottery.com",
        ),
        _g(
            "us_mn_pick_3", "us_minnesota_lottery", "US", "Minnesota Pick 3", "Pick 3 (Minnesota)",
            "digits_draw", "mixed_historical", 1990, "daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Minnesota Lottery's daily 3-digit draw running continuously since Aug 14, 1990 (13,274 draws across 37 years).",
            f"{lc}/mn/pick-3|https://www.mnlottery.com",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),

        # --- ARIZONA (NEW STATE) ---
        _g(
            "us_az_the_pick", "us_arizona_lottery", "US", "Arizona The Pick", "The Pick",
            "matrix_draw", "mixed_historical", 1984, "three_times_weekly", 6, 44, math.comb(44, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Arizona Lottery's flagship jackpot game running continuously since Oct 13, 1984 (43 years, 4,466 draws) across 5 empirically verified regimes: 6/36 (1984-1986), 6/39 (1986-1989), 6/42 (1989-1999), 6/41 (1999-2007), and 6/44 (March 31, 2007+).",
            f"{lc}/az/the-pick|https://www.arizonalottery.com",
        ),
        _g(
            "us_az_fantasy_5", "us_arizona_lottery", "US", "Arizona Fantasy 5", "Fantasy 5 (Arizona)",
            "matrix_draw", "mixed_historical", 1991, "daily", 5, 41, math.comb(41, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Arizona Lottery's daily 5-ball rolling jackpot game since Oct 4, 1991 (36 years, 10,168 draws) across 3 regimes: 5/35 (1991-2008), 5/39 (2008-2011), and 5/41 (March 3, 2011+).",
            f"{lc}/az/fantasy-5|https://www.arizonalottery.com",
        ),
        _g(
            "us_az_triple_twist", "us_arizona_lottery", "US", "Arizona Triple Twist", "Triple Twist",
            "matrix_draw", "digital_rng", 2018, "daily", 6, 42, math.comb(42, 6), 2.0, "USD", 2.0, 50.0,
            "pari_mutuel_rollover",
            "Arizona Lottery daily 6/42 jackpot game launched Dec 17, 2018 ($2 gives 3 lines; single-line odds 1 in 5,245,786).",
            f"{lc}/az/triple-twist|https://www.arizonalottery.com",
        ),

        # --- CONNECTICUT (NEW STATE) ---
        _g(
            "us_ct_lotto", "us_connecticut_lottery", "US", "Connecticut Classic Lotto!", "Lotto! (Connecticut)",
            "matrix_draw", "mechanical_air_mix", 1983, "twice_weekly", 6, 44, math.comb(44, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Connecticut Lottery Corporation's iconic Tue/Fri 6/44 state jackpot game (launched 1983; digital archive covers 2000-01-04 to present, 2,813 draws in unbroken 6/44 regime).",
            f"{lc}/ct/classic-lotto|https://www.ctlottery.org",
        ),
        _g(
            "us_ct_cash_5", "us_connecticut_lottery", "US", "Connecticut Cash5", "Cash5 (Connecticut)",
            "matrix_draw", "mechanical_air_mix", 1992, "daily", 5, 35, math.comb(35, 5), 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Connecticut Lottery daily 5/35 draw ($100,000 fixed top prize, 1 in 324,632; archived 1999-01-28 to present, 10,183 draws).",
            f"{lc}/ct/cash-5|https://www.ctlottery.org",
            rec_jp_local=100000.0, rec_jp_usd=100000.0,
        ),

        # --- OHIO ---
        _g(
            "us_oh_pick_3", "us_ohio_lottery", "US", "Ohio Pick 3", "Pick 3 (Ohio)",
            "digits_draw", "mechanical_air_mix", 1979, "twice_daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Ohio Lottery twice-daily 3-digit numbers draw (Midday & Evening; archived 1998-2026, 19,658 draws).",
            f"{lc}/oh/pick-3-evening|{lc}/oh/pick-3-midday|https://www.ohiolottery.com",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),
        _g(
            "us_oh_pick_4", "us_ohio_lottery", "US", "Ohio Pick 4", "Pick 4 (Ohio)",
            "digits_draw", "mechanical_air_mix", 1981, "twice_daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Ohio Lottery twice-daily 4-digit numbers draw (Midday & Evening; archived 1998-2026, 19,658 draws).",
            f"{lc}/oh/pick-4-evening|{lc}/oh/pick-4-midday|https://www.ohiolottery.com",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),

        # --- ILLINOIS ---
        _g(
            "us_il_lucky_day_lotto", "us_illinois_lottery", "US", "Illinois Lucky Day Lotto (formerly Little Lotto)", "Lucky Day Lotto",
            "matrix_draw", "mixed_historical", 1988, "twice_daily", 5, 45, math.comb(45, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Illinois Lottery's multi-decade 5-ball jackpot game launched June 1, 1988 as Little Lotto (>16,320 draws across Midday & Evening) spanning 4 regimes: 5/35 (1988-1994), 5/30 (1994-2004), 5/39 (2004-2014), and 5/45 (July 14, 2014+).",
            f"{lc}/il/lucky-day-lotto-evening|{lc}/il/lucky-day-lotto-midday|https://www.illinoislottery.com",
        ),
        _g(
            "us_il_pick_3", "us_illinois_lottery", "US", "Illinois Pick 3", "Pick 3 (Illinois)",
            "digits_draw", "mixed_historical", 1980, "daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Illinois Lottery evening 3-digit draw archived continuously from Jan 1, 1982 through Dec 2026 (16,345 draws across 45 years).",
            f"{lc}/il/pick-3-evening|https://www.illinoislottery.com",
            ticket_space=1000, rec_jp_local=500.0, rec_jp_usd=500.0,
        ),
        _g(
            "us_il_pick_4", "us_illinois_lottery", "US", "Illinois Pick 4", "Pick 4 (Illinois)",
            "digits_draw", "mixed_historical", 1982, "daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Illinois Lottery evening 4-digit draw archived continuously from launch Feb 16, 1982 through Dec 2026 (15,677 draws across 45 years).",
            f"{lc}/il/pick-4-evening|https://www.illinoislottery.com",
            ticket_space=10000, rec_jp_local=5000.0, rec_jp_usd=5000.0,
        ),

        # --- NEW JERSEY & COLORADO ---
        _g(
            "us_nj_pick_3", "us_new_jersey_lottery", "US", "New Jersey Pick-3", "Pick-3 (New Jersey)",
            "digits_draw", "mechanical_air_mix", 1975, "daily", 3, 10, 1000, 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "New Jersey Lottery's pioneering 3-digit numbers draw (America's first state-run daily numbers game, est. 1975; evening archive 1979-01-02 to 2026-12-21, 16,936 draws across 48 years).",
            f"{lc}/nj/pick-3-evening|https://www.njlottery.com",
            ticket_space=1000,
        ),
        _g(
            "us_nj_pick_4", "us_new_jersey_lottery", "US", "New Jersey Pick-4", "Pick-4 (New Jersey)",
            "digits_draw", "mechanical_air_mix", 1977, "daily", 4, 10, 10000, 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "New Jersey Lottery's pioneering 4-digit numbers draw launched Sep 1, 1977 (16,095 evening draws across 50 continuous years!).",
            f"{lc}/nj/pick-4-evening|https://www.njlottery.com",
            ticket_space=10000,
        ),
        _g(
            "us_co_cash_5", "us_colorado_lottery", "US", "Colorado Cash 5", "Cash 5 (Colorado)",
            "matrix_draw", "digital_rng", 1996, "daily", 5, 32, math.comb(32, 5), 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Colorado Lottery's daily 5/32 draw ($20,000 fixed top prize, 1 in 201,376) running continuously in a single unchanged 5/32 regime since Sep 20, 1996 (9,746 draws across 31 years).",
            f"{lc}/co/cash-5|https://www.coloradolottery.com/en/",
            rec_jp_local=20000.0, rec_jp_usd=20000.0,
        ),

        # --- 4 ADDITIONAL BRAND-NEW US STATES (LA, KY, SC, DE) ---
        _g(
            "us_la_lotto", "us_louisiana_lottery", "US", "Louisiana Lotto", "Lotto (Louisiana)",
            "matrix_draw", "mechanical_air_mix", 1992, "twice_weekly", 6, 42, math.comb(42, 6), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Louisiana Lottery Corporation's flagship Wed/Sat jackpot game since Feb 1, 1992 (3,379 draws across 35 years) spanning 3 regimes: 6/44 (1992-1998), 6/40 (1998-2020), and 6/42 (Aug 12, 2020+).",
            f"{lc}/la/lotto|https://louisianalottery.com",
        ),
        _g(
            "us_la_easy_5", "us_louisiana_lottery", "US", "Louisiana Easy 5", "Easy 5",
            "matrix_draw", "mechanical_air_mix", 2007, "twice_weekly", 5, 37, math.comb(37, 5), 1.0, "USD", 1.0, 50.0,
            "pari_mutuel_rollover",
            "Louisiana Lottery Wed/Sat 5/37 rolling jackpot draw running in an unbroken single matrix since Sep 19, 2007 (2,005 draws, 1 in 435,897).",
            f"{lc}/la/easy-5|https://louisianalottery.com",
        ),
        _g(
            "us_ky_cash_ball", "us_kentucky_lottery", "US", "Kentucky Cash Ball 225", "Cash Ball 225",
            "matrix_draw", "digital_rng", 2001, "daily", 4, 35, math.comb(35, 4), 1.0, "USD", 1.0, 50.0,
            "fixed_prize_table",
            "Kentucky Lottery's daily 4-ball main matrix draw launched March 6, 2001 (8,394 draws): 4/33 (2001-2017) -> 4/35 Cash Ball 225 (Jan 8, 2017+; main 4-ball draw archived).",
            f"{lc}/ky/cash-ball|https://www.kylottery.com",
            rec_jp_local=225000.0, rec_jp_usd=225000.0,
        ),
        _g(
            "us_sc_palmetto_cash_5", "us_south_carolina_lottery", "US", "South Carolina Palmetto Cash 5", "Palmetto Cash 5",
            "matrix_draw", "digital_rng", 2005, "daily", 5, 42, math.comb(42, 5), 2.0, "USD", 2.0, 50.0,
            "fixed_prize_table",
            "South Carolina Education Lottery's daily 5-ball game launched Feb 14, 2005 (7,180 draws): 5/38 ($100k top prize, 2005-2024) -> 5/42 ($200k top prize, March 18, 2024+).",
            f"{lc}/sc/palmetto-cash-5|https://www.sceducationlottery.com",
            rec_jp_local=200000.0, rec_jp_usd=200000.0,
        ),
        _g(
            "us_de_multi_win_lotto", "us_delaware_lottery", "US", "Delaware Multi-Win Lotto", "Multi-Win Lotto",
            "matrix_draw", "mechanical_air_mix", 2005, "three_times_weekly", 6, 35, math.comb(35, 6), 2.0, "USD", 2.0, 50.0,
            "pari_mutuel_rollover",
            "Delaware State Lottery Mon/Wed/Fri 6/35 rolling jackpot game running continuously since Jan 28, 2005 (4,035 draws, single-line odds 1 in 1,623,160).",
            f"{lc}/de/multi-win-lotto|https://www.delottery.com",
        ),
    ]


def build_us_lc_regimes() -> list[dict[str, Any]]:
    lc = "https://www.lotterycorner.com"
    return [
        # --- PA ---
        _r("us_pa_pick_4_r01", "us_pa_pick_4", "1980-11-22", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous 4-digit draw (Evening 1980+, Midday 2003+).", f"{lc}/pa/pick-4-evening", ticket_space=10000),
        _r("us_pa_treasure_hunt_r01", "us_pa_treasure_hunt", "2007-05-08", "", 5, 30, 1, 30, math.comb(30, 5), 1.0, "USD",
           "Continuous daily 5/30 matrix since launch 2007-05-08.", f"{lc}/pa/treasure-hunt"),
        _r("us_pa_pick_5_r01", "us_pa_pick_5", "2008-08-26", "", 5, 10, 0, 9, 100000, 1.0, "USD",
           "Continuous twice-daily 5-digit draw since 2008-08-26.", f"{lc}/pa/pick-5-evening", ticket_space=100000),
        _r("us_pa_pick_2_r01", "us_pa_pick_2", "2015-01-27", "", 2, 10, 0, 9, 100, 1.0, "USD",
           "Continuous twice-daily 2-digit draw since 2015-01-27.", f"{lc}/pa/pick-2-evening", ticket_space=100),

        # --- CA ---
        _r("us_ca_daily_3_r01", "us_ca_daily_3", "1992-04-13", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous 3-digit draw (Evening 1992+, Midday 2002+).", f"{lc}/ca/daily-3-evening", ticket_space=1000),
        _r("us_ca_daily_4_r01", "us_ca_daily_4", "2008-05-19", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous daily 4-digit draw since 2008-05-19.", f"{lc}/ca/daily-4", ticket_space=10000),

        # --- GA ---
        _r("us_ga_cash_3_r01", "us_ga_cash_3", "1993-08-10", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous 3-digit draw across Evening (1993+), Midday (1998+), and Night (2017+).", f"{lc}/ga/cash-3-evening", ticket_space=1000),
        _r("us_ga_cash_4_r01", "us_ga_cash_4", "1997-04-06", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous 4-digit draw across Evening (1997+), Midday (2001+), and Night (2001+).", f"{lc}/ga/cash-4-evening", ticket_space=10000),
        _r("us_ga_jumbo_bucks_lotto_r01", "us_ga_jumbo_bucks_lotto", "2015-02-23", "2024-11-14", 6, 47, 1, 47, math.comb(47, 6), 1.0, "USD",
           "Single 6/47 regime from launch 2015-02-23 through retirement 2024-11-14.", f"{lc}/ga/jumbo-bucks-lotto"),

        # --- MD ---
        _r("us_md_multi_match_r01", "us_md_multi_match", "2006-02-04", "", 6, 43, 1, 43, math.comb(43, 6), 2.0, "USD",
           "Continuous 6/43 matrix since launch 2006-02-04.", f"{lc}/md/multi-match"),
        _r("us_md_bonus_match_5_r01", "us_md_bonus_match_5", "2002-02-04", "", 5, 39, 1, 39, math.comb(39, 5), 1.0, "USD",
           "Continuous daily 5/39 main matrix since launch 2002-02-04.", f"{lc}/md/bonus-match-5"),
        _r("us_md_pick_3_r01", "us_md_pick_3", "1976-07-29", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous evening 3-digit draw since 1976-07-29.", f"{lc}/md/pick-3-evening", ticket_space=1000),
        _r("us_md_pick_4_r01", "us_md_pick_4", "1983-04-08", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous evening 4-digit draw since 1983-04-08.", f"{lc}/md/pick-4-evening", ticket_space=10000),

        # --- IN ---
        _r("us_in_hoosier_lotto_r01", "us_in_hoosier_lotto", "1994-09-24", "2016-04-06", 6, 48, 1, 48, math.comb(48, 6), 1.0, "USD",
           "Original Hoosier Lotto 6/48 regime (last >46 ball empirically 2016-04-02).", f"{lc}/in/lotto"),
        _r("us_in_hoosier_lotto_r02", "us_in_hoosier_lotto", "2016-04-09", "", 6, 46, 1, 46, math.comb(46, 6), 2.0, "USD",
           "Matrix trimmed 48->46 (6/46) effective April 9, 2016; optional +PLUS add-on launched.", f"{lc}/in/lotto"),
        _r("us_in_cash_5_r01", "us_in_cash_5", "2012-11-04", "2014-04-12", 5, 39, 1, 39, math.comb(39, 5), 1.0, "USD",
           "Launch Indiana Cash 5 regime: 5/39.", f"{lc}/in/cash-5"),
        _r("us_in_cash_5_r02", "us_in_cash_5", "2014-04-13", "2017-06-17", 5, 41, 1, 41, math.comb(41, 5), 1.0, "USD",
           "Expanded pool 39->41 (5/41; first >39 ball empirically 2014-04-16).", f"{lc}/in/cash-5"),
        _r("us_in_cash_5_r03", "us_in_cash_5", "2017-06-18", "", 5, 45, 1, 45, math.comb(45, 5), 1.0, "USD",
           "Expanded pool 41->45 (5/45; first >41 ball empirically 2017-06-19).", f"{lc}/in/cash-5"),
        _r("us_in_daily_3_r01", "us_in_daily_3", "1990-07-02", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous evening 3-digit draw since 1990-07-02.", f"{lc}/in/daily3-evening", ticket_space=1000),
        _r("us_in_daily_4_r01", "us_in_daily_4", "1990-07-02", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous evening 4-digit draw since 1990-07-02.", f"{lc}/in/daily4-evening", ticket_space=10000),

        # --- MO ---
        _r("us_mo_lotto_r01", "us_mo_lotto", "1998-01-03", "2025-10-18", 6, 44, 1, 44, math.comb(44, 6), 1.0, "USD",
           "Continuous 6/44 matrix (archived 1998-2025 through retirement Oct 18, 2025).", f"{lc}/mo/lotto"),
        _r("us_mo_show_me_cash_r01", "us_mo_show_me_cash", "2008-09-08", "", 5, 39, 1, 39, math.comb(39, 5), 1.0, "USD",
           "Continuous daily 5/39 matrix since launch 2008-09-08.", f"{lc}/mo/show-me-cash"),

        # --- OR ---
        _r("us_or_megabucks_r01", "us_or_megabucks", "1998-07-04", "2001-06-04", 6, 44, 1, 44, math.comb(44, 6), 1.0, "USD",
           "Pre-expansion Oregon Megabucks 6/44 regime (archived 1998-2001).", f"{lc}/or/mega-bucks"),
        _r("us_or_megabucks_r02", "us_or_megabucks", "2001-06-06", "", 6, 48, 1, 48, math.comb(48, 6), 1.0, "USD",
           "Expanded pool 44->48 (6/48) effective June 6, 2001 (empirically verified first >44 ball 2001-06-06).", f"{lc}/or/mega-bucks"),
        _r("us_or_win_for_life_r01", "us_or_win_for_life", "2001-02-19", "", 4, 77, 1, 77, math.comb(77, 4), 2.0, "USD",
           "Continuous 4/77 annuity draw matrix (archived 2001-present).", f"{lc}/or/win-for-life"),

        # --- WI ---
        _r("us_wi_megabucks_r01", "us_wi_megabucks", "1992-06-20", "", 6, 49, 1, 49, math.comb(49, 6), 1.0, "USD",
           "Continuous unchanged 6/49 matrix since launch 1992-06-20.", f"{lc}/wi/megabucks"),
        _r("us_wi_badger_5_r01", "us_wi_badger_5", "2003-02-17", "", 5, 31, 1, 31, math.comb(31, 5), 1.0, "USD",
           "Continuous unchanged daily 5/31 matrix since launch 2003-02-17.", f"{lc}/wi/badger-5"),
        _r("us_wi_supercash_r01", "us_wi_supercash", "1991-02-04", "2005-10-22", 6, 36, 1, 36, math.comb(36, 6), 1.0, "USD",
           "Original Wisconsin SuperCash! 6/36 matrix (1991-2005).", f"{lc}/wi/super-cash"),
        _r("us_wi_supercash_r02", "us_wi_supercash", "2005-10-23", "", 6, 39, 1, 39, math.comb(39, 6), 1.0, "USD",
           "Expanded pool 36->39 (6/39) effective Oct 23, 2005 (empirically verified first >36 ball 2005-10-24).", f"{lc}/wi/super-cash"),
        _r("us_wi_all_or_nothing_r01", "us_wi_all_or_nothing", "2019-04-07", "", 11, 22, 1, 22, math.comb(22, 11) // 2, 2.0, "USD",
           "Continuous symmetric 11/22 draw (Evening 2019+, Midday 2020+).", f"{lc}/wi/all-or-nothing-evening"),

        # --- MN ---
        _r("us_mn_gopher_5_r01", "us_mn_gopher_5", "2005-09-23", "", 5, 47, 1, 47, math.comb(47, 5), 1.0, "USD",
           "Continuous 5/47 matrix (archived 2005-present).", f"{lc}/mn/gopher-5"),
        _r("us_mn_northstar_cash_r01", "us_mn_northstar_cash", "2003-10-07", "2025-01-07", 5, 31, 1, 31, math.comb(31, 5), 1.0, "USD",
           "Northstar Cash 5/31 era through Jan 7, 2025.", f"{lc}/mn/north-5"),
        _r("us_mn_northstar_cash_r02", "us_mn_northstar_cash", "2025-01-08", "", 5, 34, 1, 34, math.comb(34, 5), 1.0, "USD",
           "Rebranded North 5 and expanded pool 31->34 (5/34) effective Jan 8, 2025 (first >31 ball 2025-01-09).", f"{lc}/mn/north-5"),
        _r("us_mn_pick_3_r01", "us_mn_pick_3", "1990-08-14", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous daily 3-digit draw since 1990-08-14.", f"{lc}/mn/pick-3", ticket_space=1000),

        # --- AZ (5-REGIME THE PICK + 3-REGIME FANTASY 5 + TRIPLE TWIST) ---
        _r("us_az_the_pick_r01", "us_az_the_pick", "1984-10-13", "1986-10-15", 6, 36, 1, 36, math.comb(36, 6), 1.0, "USD",
           "Inaugural Arizona Lotto 6/36 regime (1984-1986).", f"{lc}/az/the-pick"),
        _r("us_az_the_pick_r02", "us_az_the_pick", "1986-10-18", "1989-07-12", 6, 39, 1, 39, math.comb(39, 6), 1.0, "USD",
           "Expanded pool 36->39 (6/39; empirically verified first >36 ball 1986-10-18).", f"{lc}/az/the-pick"),
        _r("us_az_the_pick_r03", "us_az_the_pick", "1989-07-15", "1999-11-10", 6, 42, 1, 42, math.comb(42, 6), 1.0, "USD",
           "Expanded pool 39->42 (6/42; first >39 ball 1989-07-15; last >41 ball 1999-11-06).", f"{lc}/az/the-pick"),
        _r("us_az_the_pick_r04", "us_az_the_pick", "1999-11-13", "2007-03-28", 6, 41, 1, 41, math.comb(41, 6), 1.0, "USD",
           "Trimmed pool 42->41 (6/41, Nov 1999 through March 2007).", f"{lc}/az/the-pick"),
        _r("us_az_the_pick_r05", "us_az_the_pick", "2007-03-31", "", 6, 44, 1, 44, math.comb(44, 6), 1.0, "USD",
           "Expanded pool 41->44 (6/44; empirically verified first >42 ball 2007-03-31).", f"{lc}/az/the-pick"),
        _r("us_az_fantasy_5_r01", "us_az_fantasy_5", "1991-10-04", "2008-04-22", 5, 35, 1, 35, math.comb(35, 5), 1.0, "USD",
           "Original Arizona Fantasy 5 5/35 regime (1991-2008).", f"{lc}/az/fantasy-5"),
        _r("us_az_fantasy_5_r02", "us_az_fantasy_5", "2008-04-23", "2011-03-02", 5, 39, 1, 39, math.comb(39, 5), 1.0, "USD",
           "Expanded pool 35->39 (5/39; first >35 ball empirically 2008-04-24).", f"{lc}/az/fantasy-5"),
        _r("us_az_fantasy_5_r03", "us_az_fantasy_5", "2011-03-03", "", 5, 41, 1, 41, math.comb(41, 5), 1.0, "USD",
           "Expanded pool 39->41 (5/41; first >39 ball empirically 2011-03-04).", f"{lc}/az/fantasy-5"),
        _r("us_az_triple_twist_r01", "us_az_triple_twist", "2018-12-17", "", 6, 42, 1, 42, math.comb(42, 6), 2.0, "USD",
           "Continuous daily 6/42 matrix since launch 2018-12-17.", f"{lc}/az/triple-twist"),

        # --- CT ---
        _r("us_ct_lotto_r01", "us_ct_lotto", "2000-01-04", "", 6, 44, 1, 44, math.comb(44, 6), 1.0, "USD",
           "Continuous 6/44 Classic Lotto! regime (archived 2000-present).", f"{lc}/ct/classic-lotto"),
        _r("us_ct_cash_5_r01", "us_ct_cash_5", "1999-01-28", "", 5, 35, 1, 35, math.comb(35, 5), 1.0, "USD",
           "Continuous daily 5/35 matrix (archived 1999-present).", f"{lc}/ct/cash-5"),

        # --- OH ---
        _r("us_oh_pick_3_r01", "us_oh_pick_3", "1998-01-01", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous twice-daily 3-digit draw (archived 1998-present).", f"{lc}/oh/pick-3-evening", ticket_space=1000),
        _r("us_oh_pick_4_r01", "us_oh_pick_4", "1998-01-01", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous twice-daily 4-digit draw (archived 1998-present).", f"{lc}/oh/pick-4-evening", ticket_space=10000),

        # --- IL (4-REGIME LUCKY DAY LOTTO + PICK 3/4) ---
        _r("us_il_lucky_day_lotto_r01", "us_il_lucky_day_lotto", "1988-06-01", "1994-10-28", 5, 35, 1, 35, math.comb(35, 5), 1.0, "USD",
           "Original Little Lotto 5/35 regime (empirically verified last >30 ball 1994-10-26).", f"{lc}/il/lucky-day-lotto-evening"),
        _r("us_il_lucky_day_lotto_r02", "us_il_lucky_day_lotto", "1994-10-29", "2004-02-24", 5, 30, 1, 30, math.comb(30, 5), 1.0, "USD",
           "Trimmed Little Lotto 5/30 regime (Oct 1994 through Feb 24, 2004).", f"{lc}/il/lucky-day-lotto-evening"),
        _r("us_il_lucky_day_lotto_r03", "us_il_lucky_day_lotto", "2004-02-25", "2014-07-13", 5, 39, 1, 39, math.comb(39, 5), 1.0, "USD",
           "Expanded 30->39 (5/39) on Feb 25, 2004; rebranded Lucky Day Lotto & added Midday June 2013.", f"{lc}/il/lucky-day-lotto-evening"),
        _r("us_il_lucky_day_lotto_r04", "us_il_lucky_day_lotto", "2014-07-14", "", 5, 45, 1, 45, math.comb(45, 5), 1.0, "USD",
           "Expanded 39->45 (5/45) effective July 14, 2014 (empirically verified first >39 ball 2014-07-14).", f"{lc}/il/lucky-day-lotto-evening"),
        _r("us_il_pick_3_r01", "us_il_pick_3", "1982-01-01", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous evening 3-digit draw (archived 1982-present).", f"{lc}/il/pick-3-evening", ticket_space=1000),
        _r("us_il_pick_4_r01", "us_il_pick_4", "1982-02-16", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous evening 4-digit draw since launch 1982-02-16.", f"{lc}/il/pick-4-evening", ticket_space=10000),

        # --- NJ & CO ---
        _r("us_nj_pick_3_r01", "us_nj_pick_3", "1979-01-02", "", 3, 10, 0, 9, 1000, 1.0, "USD",
           "Continuous evening 3-digit draw (archived 1979-present).", f"{lc}/nj/pick-3-evening", ticket_space=1000),
        _r("us_nj_pick_4_r01", "us_nj_pick_4", "1977-09-01", "", 4, 10, 0, 9, 10000, 1.0, "USD",
           "Continuous evening 4-digit draw since launch 1977-09-01.", f"{lc}/nj/pick-4-evening", ticket_space=10000),
        _r("us_co_cash_5_r01", "us_co_cash_5", "1996-09-20", "", 5, 32, 1, 32, math.comb(32, 5), 1.0, "USD",
           "Continuous daily 5/32 matrix since launch 1996-09-20.", f"{lc}/co/cash-5"),

        # --- LA, KY, SC, DE ---
        _r("us_la_lotto_r01", "us_la_lotto", "1992-02-01", "1998-04-15", 6, 44, 1, 44, math.comb(44, 6), 1.0, "USD",
           "Launch Louisiana Lotto 6/44 regime (last >40 ball empirically 1998-04-15).", f"{lc}/la/lotto"),
        _r("us_la_lotto_r02", "us_la_lotto", "1998-04-18", "2020-08-08", 6, 40, 1, 40, math.comb(40, 6), 1.0, "USD",
           "Trimmed pool 44->40 (6/40) from April 18, 1998 through Aug 8, 2020.", f"{lc}/la/lotto"),
        _r("us_la_lotto_r03", "us_la_lotto", "2020-08-12", "", 6, 42, 1, 42, math.comb(42, 6), 1.0, "USD",
           "Expanded pool 40->42 (6/42) effective Aug 12, 2020 (first >40 ball empirically 2020-08-12).", f"{lc}/la/lotto"),
        _r("us_la_easy_5_r01", "us_la_easy_5", "2007-09-19", "", 5, 37, 1, 37, math.comb(37, 5), 1.0, "USD",
           "Continuous twice-weekly 5/37 matrix since launch 2007-09-19.", f"{lc}/la/easy-5"),
        _r("us_ky_cash_ball_r01", "us_ky_cash_ball", "2001-03-06", "2017-01-07", 4, 33, 1, 33, math.comb(33, 4), 1.0, "USD",
           "Original Kentucky Cash Ball 4/33 main matrix (2001-2017).", f"{lc}/ky/cash-ball"),
        _r("us_ky_cash_ball_r02", "us_ky_cash_ball", "2017-01-08", "", 4, 35, 1, 35, math.comb(35, 4), 1.0, "USD",
           "Expanded main matrix 33->35 (Cash Ball 225) effective Jan 8, 2017 (first >33 ball 2017-01-09).", f"{lc}/ky/cash-ball"),
        _r("us_sc_palmetto_cash_5_r01", "us_sc_palmetto_cash_5", "2005-02-14", "2024-03-17", 5, 38, 1, 38, math.comb(38, 5), 1.0, "USD",
           "Original South Carolina Palmetto Cash 5 5/38 matrix (2005-2024).", f"{lc}/sc/palmetto-cash-5"),
        _r("us_sc_palmetto_cash_5_r02", "us_sc_palmetto_cash_5", "2024-03-18", "", 5, 42, 1, 42, math.comb(42, 5), 2.0, "USD",
           "Expanded pool 38->42 (5/42; $200k top prize) effective March 18, 2024 (first >38 ball 2024-03-18).", f"{lc}/sc/palmetto-cash-5"),
        _r("us_de_multi_win_lotto_r01", "us_de_multi_win_lotto", "2005-01-28", "", 6, 35, 1, 35, math.comb(35, 6), 2.0, "USD",
           "Continuous Mon/Wed/Fri 6/35 matrix since launch 2005-01-28.", f"{lc}/de/multi-win-lotto"),
    ]
