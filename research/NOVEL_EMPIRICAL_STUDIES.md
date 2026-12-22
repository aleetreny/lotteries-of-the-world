# Lottery Atlas — Five World-First Empirical Studies (Novelty Frontier Results)

Every table and regression below was computed reproducibly from `data/db/lottery_atlas.duckdb` following the adversarial kill-tests in [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md).

---

## Study 1 (Q2 `TRUE_NOVELTY`) — The Global "Lottery Gini": Prize Concentration Across Flagship National Lotteries

Exact discrete Lorenz/Gini coefficients computed across **60 complete flagship national lotteries** on all 6 continents, separating **Winner-Gini** (inequality among winning tickets) from **All-Ticket Gini** ($G_{\text{all}} = (1 - H) + H \cdot G_{\text{winner}}$, inequality across every ticket bought).

### Most Egalitarian National Lotteries on Earth (Lowest All-Ticket Gini)

| iso2   | game_id                 | game_name                                       | mechanic_family       |   top_tier_odds |   top_tier_pool_share_pct |   overall_hit_rate_pct |   winner_gini |   all_ticket_gini |
|:-------|:------------------------|:------------------------------------------------|:----------------------|----------------:|--------------------------:|-----------------------:|--------------:|------------------:|
| NL     | nl_staatsloterij        | Staatsloterij (Dutch State Lottery)             | passive_raffle_ticket |          100000 |                      1.72 |                51.111  |        0.1171 |           0.54873 |
| ES     | es_el_nino              | El Nino (Epiphany Extraordinary Lottery)        | passive_raffle_ticket |          100000 |                     14.29 |                37.92   |        0.425  |           0.78196 |
| INTL   | eu_eurodreams           | EuroDreams                                      | annuity_matrix        |        19191900 |                     42.38 |                21.4658 |        0.5765 |           0.90908 |
| MX     | mx_sorteo_mayor         | Sorteo Mayor                                    | passive_raffle_ticket |           60000 |                     35.9  |                20.9383 |        0.6092 |           0.91817 |
| FR     | fr_loto                 | FDJ Loto                                        | matrix_plus_bonus     |        19068840 |                     28.72 |                16.7077 |        0.5776 |           0.92943 |
| BR     | br_lotofacil            | Lotofacil                                       | matrix_draw           |         3268760 |                     34.97 |                10.5889 |        0.4927 |           0.94628 |
| ES     | es_el_gordo_navidad     | El Gordo de Navidad (Spanish Christmas Lottery) | passive_raffle_ticket |          100000 |                     28.57 |                15.304  |        0.6762 |           0.95044 |
| GB     | gb_thunderball          | UK National Lottery Thunderball                 | matrix_plus_bonus     |         8060598 |                     11.73 |                 8.0752 |        0.4057 |           0.95201 |
| MX     | mx_melate               | Melate                                          | matrix_plus_bonus     |        32468436 |                     43.66 |                11.9044 |        0.6075 |           0.95327 |
| US     | us_millionaire_for_life | Millionaire For Life                            | annuity_matrix        |        22910580 |                     29.71 |                11.8096 |        0.6321 |           0.95655 |
| BR     | br_loteria_federal      | Loteria Federal                                 | passive_raffle_ticket |          100000 |                     48.52 |                10.007  |        0.6114 |           0.96112 |
| AE     | ae_lucky_day            | The UAE Lottery — Lucky Day                     | matrix_plus_bonus     |         8835372 |                     16.73 |                 8.3521 |        0.5882 |           0.9656  |
| ES     | es_la_primitiva         | La Primitiva                                    | matrix_plus_bonus     |       139838160 |                     11.23 |                11.8638 |        0.7461 |           0.96988 |
| ES     | es_bonoloto             | BonoLoto                                        | matrix_plus_bonus     |        13983816 |                     25.27 |                11.8638 |        0.7462 |           0.96989 |
| JP     | jp_nenmatsu_jumbo       | Nenmatsu Jumbo Takarakuji (Year-End Jumbo)      | passive_raffle_ticket |        20000000 |                     23.33 |                11.3012 |        0.7432 |           0.97098 |

### Most Top-Concentrated National Lotteries on Earth (Highest Winner-Gini)

| iso2   | game_id               | game_name                                     | mechanic_family       |   top_tier_odds |   top_tier_pool_share_pct |   overall_hit_rate_pct |   winner_gini |   all_ticket_gini |
|:-------|:----------------------|:----------------------------------------------|:----------------------|----------------:|--------------------------:|-----------------------:|--------------:|------------------:|
| AR     | ar_quini_6            | Quini 6                                       | matrix_draw           |         9366819 |                     84.34 |                 0.1275 |        0.9606 |           0.99995 |
| PE     | pe_la_tinka           | La Tinka                                      | matrix_plus_bonus     |        22957480 |                     84.17 |                 2.4763 |        0.9305 |           0.99828 |
| GR     | gr_tzoker             | Greek Tzoker                                  | matrix_plus_bonus     |        24435180 |                     65.96 |                 2.9293 |        0.9075 |           0.99729 |
| BR     | br_quina              | Quina                                         | matrix_draw           |        24040016 |                     65    |                 2.9259 |        0.8919 |           0.99684 |
| VN     | vn_vietlott_power_655 | Vietlott Power 6/55                           | matrix_plus_bonus     |        28989675 |                     68.12 |                 1.3329 |        0.8764 |           0.99835 |
| NZ     | nz_lotto_powerball    | Lotto NZ & Powerball                          | matrix_plus_bonus     |        53737320 |                     82.04 |                 0.3911 |        0.8658 |           0.99948 |
| US     | us_powerball          | Powerball                                     | matrix_plus_bonus     |       292201338 |                     68.01 |                 4.0214 |        0.8383 |           0.9935  |
| IE     | ie_lotto              | Irish Lotto                                   | matrix_plus_bonus     |        10737573 |                     59.32 |                 3.4826 |        0.831  |           0.99411 |
| CO     | co_baloto             | Baloto                                        | matrix_plus_bonus     |        15401568 |                     73.49 |                 6.9533 |        0.8297 |           0.98816 |
| HK     | hk_mark_six           | Hong Kong Mark Six                            | matrix_plus_bonus     |        13983816 |                     26    |                 1.8638 |        0.8292 |           0.99682 |
| CA     | ca_lotto_649          | Lotto 6/49                                    | matrix_plus_bonus     |         5000000 |                     36.98 |                15.1016 |        0.825  |           0.97357 |
| RO     | ro_loto_6_49          | Romania Loto 6/49                             | matrix_draw           |        13983816 |                     49.91 |                 1.8638 |        0.8139 |           0.99653 |
| BR     | br_mega_sena          | Mega-Sena                                     | matrix_draw           |        50063860 |                     62    |                 0.0435 |        0.8043 |           0.99991 |
| CA     | ca_lotto_max          | Lotto Max                                     | matrix_plus_bonus     |       133784560 |                     53    |                 4.2849 |        0.7983 |           0.99136 |
| PT     | pt_lotaria_classica   | Lotaria Classica (Portuguese Classic Lottery) | passive_raffle_ticket |          100000 |                     74.18 |                 0.009  |        0.7846 |           0.99998 |

### By Mechanic Family (Median Gini & Hit Rate)

| mechanic_family       |   n_games |   median_top_share_pct |   median_hit_rate_pct |   median_winner_gini |   median_all_ticket_gini |
|:----------------------|----------:|-----------------------:|----------------------:|---------------------:|-------------------------:|
| annuity_matrix        |         2 |                 36.045 |               16.6377 |               0.6043 |                   0.9328 |
| digits_draw           |         1 |                 30.35  |                0.23   |               0.5444 |                   0.999  |
| matrix_draw           |         8 |                 46.955 |                1.8638 |               0.7508 |                   0.9954 |
| matrix_plus_bonus     |        39 |                 37.78  |                4.0214 |               0.6913 |                   0.987  |
| passive_raffle_ticket |         9 |                 23.33  |               11.3012 |               0.6114 |                   0.9611 |
| regional_wheels       |         1 |                  6.82  |                5.814  |               0.66   |                   0.9802 |

---

## Study 2 (Q3 `TRUE_NOVELTY`) — The 70-Year Global "Jackpot Fatigue" Arms Race (1960–2026)

Tracking **103 multi-regime national/state matrix lotteries** (out of 455 exact historical rule regimes) across decades:
- **Expanded harder (odds raised):** 72 games
- **Rolled back easier (player backlash / redesign):** 14 games
- **Odds unchanged across price/bonus reforms:** 17 games

### Global Odds Escalation Trajectory by Decade (1960–2026)

|   year |   n_active_games |      median_odds |    p75_odds |    p90_odds |    max_odds |   pct_over_50m_odds |   pct_over_100m_odds |
|-------:|-----------------:|-----------------:|------------:|------------:|------------:|--------------------:|---------------------:|
|   1960 |               27 | 100000           | 1.39838e+07 | 2.597e+07   | 4.39493e+07 |                 0   |                  0   |
|   1970 |               36 |      1e+06       | 1.1596e+07  | 2.89665e+07 | 4.39493e+07 |                 0   |                  0   |
|   1980 |               48 |      3.13131e+06 | 1.1596e+07  | 1.57887e+07 | 4.39493e+07 |                 0   |                  0   |
|   1990 |               80 |      5.24579e+06 | 1.39838e+07 | 2.02957e+07 | 2.3606e+08  |                 1.2 |                  1.2 |
|   2000 |              144 |      7.05905e+06 | 1.39838e+07 | 3.67396e+07 | 9.56152e+16 |                 5.6 |                  2.8 |
|   2005 |              178 |      6.72452e+06 | 1.39838e+07 | 4.39493e+07 | 9.56152e+16 |                 5.1 |                  3.4 |
|   2010 |              215 |      8.14506e+06 | 1.53809e+07 | 4.39493e+07 | 9.56152e+16 |                 4.7 |                  2.8 |
|   2015 |              244 |      8.14506e+06 | 1.90688e+07 | 4.39493e+07 | 9.56152e+16 |                 6.1 |                  3.3 |
|   2020 |              267 |      8.14506e+06 | 1.95344e+07 | 4.39493e+07 | 9.56152e+16 |                 6.7 |                  3.7 |
|   2026 |              284 |      6.72452e+06 | 1.93939e+07 | 4.39493e+07 | 9.56152e+16 |                 7   |                  4.6 |

### Top 15 Steepest Matrix Escalations in Lottery History

| game_id            | iso2   | country_name_en   | region   | game_name                                          |   n_regimes |   first_year |   latest_regime_year | initial_matrix   | latest_matrix   |   initial_odds |   latest_odds |   odds_multiplier |   delta_log10_odds | direction       |
|:-------------------|:-------|:------------------|:---------|:---------------------------------------------------|------------:|-------------:|---------------------:|:-----------------|:----------------|---------------:|--------------:|------------------:|-------------------:|:----------------|
| tr_sayisal_loto    | TR     | Türkiye           | Asia     | Turkey Çılgın Sayısal Loto (formerly Sayısal Loto) |           2 |         1996 |                 2020 | 6/49             | 6/90+1/90       |       13983816 |     622614630 |            44.524 |              1.649 | expanded_harder |
| ar_quini_6         | AR     | Argentina         | Americas | Quini 6                                            |           4 |         1988 |                 2000 | 6/30             | 6/46            |         593775 |       9366819 |            15.775 |              1.198 | expanded_harder |
| nz_lotto_powerball | NZ     | New Zealand       | Oceania  | Lotto NZ & Powerball                               |           4 |         1987 |                 2026 | 6/40+1/40        | 6/40+1/14       |        3838380 |      53737320 |            14     |              1.146 | expanded_harder |
| us_ma_megabucks    | US     | United States     | Americas | Massachusetts Megabucks                            |           5 |         1982 |                 2023 | 6/30             | 6/44            |         593775 |       7059052 |            11.888 |              1.075 | expanded_harder |
| pe_la_tinka        | PE     | Peru              | Americas | La Tinka                                           |           6 |         1994 |                 2026 | 6/36             | 6/53+1/53       |        1947792 |      22957480 |            11.786 |              1.071 | expanded_harder |
| es_la_primitiva    | ES     | Spain             | Europe   | La Primitiva                                       |           3 |         1985 |                 2012 | 6/49+1/49        | 6/49+2/49       |       13983816 |     139838160 |            10     |              1     | expanded_harder |
| de_lotto_6aus49    | DE     | Germany           | Europe   | German Lotto 6aus49                                |           2 |         1955 |                 1991 | 6/49             | 6/49+1/10       |       13983816 |     139838160 |            10     |              1     | expanded_harder |
| mx_melate          | MX     | Mexico            | Americas | Melate                                             |           5 |         1984 |                 2007 | 6/39+1/39        | 6/56+1/56       |        3262623 |      32468436 |             9.952 |              0.998 | expanded_harder |
| ch_swiss_lotto     | CH     | Switzerland       | Europe   | Swiss Lotto                                        |           4 |         1970 |                 2013 | 6/40+1/40        | 6/42+1/6        |        3838380 |      31474716 |             8.2   |              0.914 | expanded_harder |
| au_oz_lotto        | AU     | Australia         | Oceania  | Oz Lotto                                           |           3 |         1994 |                 2022 | 6/45+2/45        | 7/47+3/47       |        8145060 |      62891499 |             7.721 |              0.888 | expanded_harder |
| hk_mark_six        | HK     | Hong Kong         | Asia     | Hong Kong Mark Six                                 |           6 |         1976 |                 2002 | 6/36+1/36        | 6/49+1/49       |        1947792 |      13983816 |             7.179 |              0.856 | expanded_harder |
| us_fl_fantasy_5    | US     | United States     | Americas | Florida Fantasy 5                                  |           2 |         1995 |                 2001 | 5/26             | 5/36            |          65780 |        376992 |             5.731 |              0.758 | expanded_harder |
| ie_lotto           | IE     | Ireland           | Europe   | Irish Lotto                                        |           5 |         1988 |                 2015 | 6/36             | 6/47+1/47       |        1947792 |      10737573 |             5.513 |              0.741 | expanded_harder |
| us_mega_millions   | US     | United States     | Americas | Mega Millions                                      |           7 |         1996 |                 2025 | 5/50+1/25        | 5/70+1/24       |       52969000 |     290472336 |             5.484 |              0.739 | expanded_harder |
| us_powerball       | US     | United States     | Americas | Powerball                                          |           7 |         1992 |                 2015 | 5/45+1/45        | 5/69+1/26       |       54979155 |     292201338 |             5.315 |              0.725 | expanded_harder |

### Rare Player-Backlash Rollbacks (Games That Made Jackpots Easier)

| game_id             | iso2   | country_name_en   | region   | game_name                          |   n_regimes |   first_year |   latest_regime_year | initial_matrix   | latest_matrix   |   initial_odds |   latest_odds |   odds_multiplier |   delta_log10_odds | direction          |
|:--------------------|:-------|:------------------|:---------|:-----------------------------------|------------:|-------------:|---------------------:|:-----------------|:----------------|---------------:|--------------:|------------------:|-------------------:|:-------------------|
| mz_mega_jackpot     | MZ     | Mozambique        | Africa   | Mozambique SOJOGO Mega Jackpot     |           2 |         2020 |                 2021 | 6/50             | 5/30            |       15890700 |        142506 |             0.009 |             -2.047 | rolled_back_easier |
| ar_loto_plus        | AR     | Argentina         | Americas | Loto Plus                          |           2 |         1990 |                 2022 | 6/42+2/10        | 6/46+1/10       |      236060370 |       9366819 |             0.04  |             -1.401 | rolled_back_easier |
| pr_loto_cash        | PR     | Puerto Rico       | Americas | Loto Cash (formerly Loto Plus)     |           2 |         2015 |                 2021 | 5/40+1/15        | 5/35+1/10       |        9870120 |       3246320 |             0.329 |             -0.483 | rolled_back_easier |
| pr_revancha_x2      | PR     | Puerto Rico       | Americas | Revancha X2                        |           2 |         2015 |                 2021 | 5/40+1/15        | 5/35+1/10       |        9870120 |       3246320 |             0.329 |             -0.483 | rolled_back_easier |
| hr_loto_7           | HR     | Croatia           | Europe   | Croatia Loto 7                     |           2 |         1985 |                 2018 | 7/39             | 7/35+1/35       |       15380937 |       6724520 |             0.437 |             -0.359 | rolled_back_easier |
| pl_mini_lotto       | PL     | Poland            | Europe   | Polish Mini Lotto 5/42             |           2 |         1976 |                 1979 | 5/49             | 5/42            |        1906884 |        850668 |             0.446 |             -0.351 | rolled_back_easier |
| si_loto             | SI     | Slovenia          | Europe   | Slovenia Loto (Loterija Slovenije) |           2 |         1991 |                 2023 | 7/39+1/39        | 6/44+1/44       |       15380937 |       7059052 |             0.459 |             -0.338 | rolled_back_easier |
| us_tx_cash_five     | US     | United States     | Americas | Texas Cash Five                    |           3 |         1995 |                 2018 | 5/39             | 5/35            |         575757 |        324632 |             0.564 |             -0.249 | rolled_back_easier |
| us_co_lotto         | US     | United States     | Americas | Colorado Lotto+                    |           2 |         1989 |                 2019 | 6/42             | 6/40            |        5245786 |       3838380 |             0.732 |             -0.136 | rolled_back_easier |
| us_la_lotto         | US     | United States     | Americas | Louisiana Lotto                    |           3 |         1992 |                 2020 | 6/44             | 6/42            |        7059052 |       5245786 |             0.743 |             -0.129 | rolled_back_easier |
| sk_euromiliony      | SK     | Slovakia          | Europe   | Slovakia TIPOS Euromiliony         |           2 |         2004 |                 2013 | 7/35+1/5         | 7/33+1/6        |       33622600 |      25632288 |             0.762 |             -0.118 | rolled_back_easier |
| us_in_hoosier_lotto | US     | United States     | Americas | Indiana Hoosier Lotto              |           2 |         1994 |                 2016 | 6/48             | 6/46            |       12271512 |       9366819 |             0.763 |             -0.117 | rolled_back_easier |

---

## Study 3 (Q4 `TRUE_NOVELTY`) — Cross-Cultural "Conscious Selection Tax" Measured Directly From Real Jackpot Winners

Using actual historical `jackpot_winners` counts across matrix lotteries with pool $N \ge 35$, we estimate a **within-`(game_id, regime_id, draw_year)` fixed-effects model** of $\ln(\text{jackpot\_winners} \mid \text{winners} \ge 1)$ on draw composition: calendar-number share ($\le 31$), adjacent consecutive pairs, East Asian auspicious digit `8` vs. tetraphobic digit `4`, Western lucky `7`, and unlucky `13`.

### Pooled Within-Fixed-Effects Results by Cultural Sphere

| cultural_sphere   |   n_games |   n_countries |   n_winning_draws_fe |   beta_calendar_1_31 |   calendar_winner_mult_0_to_100pct |   p_calendar |   beta_digit_8 |   p_digit_8 |   beta_digit_4 |   p_digit_4 |   beta_lucky_7 |   p_lucky_7 |   beta_unlucky_13 |   p_unlucky_13 |   beta_consec_pair |   p_consec_pair |
|:------------------|----------:|--------------:|---------------------:|---------------------:|-----------------------------------:|-------------:|---------------:|------------:|---------------:|------------:|---------------:|------------:|------------------:|---------------:|-------------------:|----------------:|
| Europe            |        20 |            10 |                17469 |               0.4354 |                               1.55 |  2.94455e-68 |         0.0304 |    0.402979 |         0.0216 |  0.538097   |         0.1065 | 1.24562e-15 |            0.0558 |    1.93706e-05 |            -0.0805 |     2.90507e-33 |
| Anglo-Pacific     |        12 |             3 |                11137 |               0.4151 |                               1.51 |  9.57579e-50 |        -0.0446 |    0.287077 |        -0.1069 |  0.00567671 |         0.0586 | 3.16086e-05 |           -0.0086 |    0.548317    |            -0.0426 |     7.58018e-10 |
| Latin America     |         7 |             3 |                 4447 |               0.321  |                               1.38 |  1.11721e-09 |         0.0823 |    0.343348 |         0.0092 |  0.911714   |         0.1604 | 2.0867e-05  |            0.1204 |    0.00515836  |            -0.018  |     0.409797    |
| Asia              |         1 |             1 |                  362 |               0.2981 |                               1.35 |  0.0275098   |        -0.1109 |    0.623896 |        -0.2807 |  0.11411    |        -0.0815 | 0.17972     |            0.0551 |    0.413541    |            -0.0078 |     0.812416    |
| East & SE Asia    |        10 |             5 |                 7059 |               0.2384 |                               1.27 |  5.32895e-07 |         0.0817 |    0.219762 |        -0.116  |  0.0641095  |         0.0319 | 0.14158     |           -0.0341 |    0.0984078   |             0.0173 |     0.112595    |

### Per-Game Calendar-Number (`1–31`) Winner-Sharing Multiplier (Top 20 Games)

| iso2   | cultural_sphere   | game_id               |   main_pool_n |   n_draws |   n_winning_draws |   mean_winners_all_calendar_1_31 |   mean_winners_high_balls_gt31 |   calendar_sharing_ratio |   spearman_rho_cal_all |   ols_beta_frac_cal_cond |   ols_beta_digit8_cond |   ols_beta_digit4_cond |
|:-------|:------------------|:----------------------|--------------:|----------:|------------------:|---------------------------------:|-------------------------------:|-------------------------:|-----------------------:|-------------------------:|-----------------------:|-----------------------:|
| US     | Anglo-Pacific     | us_ma_megabucks       |            49 |      3913 |               767 |                             1.56 |                           0.04 |                    41.05 |                 0.3982 |                    1.046 |                 -0.153 |                 -0.278 |
| GB     | Europe            | gb_lotto              |            59 |      3234 |              1779 |                             3.72 |                           1.02 |                     3.66 |                 0.3085 |                    0.068 |                  0.001 |                  0.185 |
| AU     | Anglo-Pacific     | au_saturday_lotto     |            45 |      1466 |              1456 |                            10.28 |                           5.69 |                     1.81 |                 0.2494 |                    0.911 |                  0.229 |                 -0.284 |
| PH     | East & SE Asia    | ph_lotto_642          |            42 |       459 |                66 |                             0.44 |                           0.03 |                    12.79 |                 0.23   |                    0.128 |                 -0.175 |                  0.408 |
| PH     | East & SE Asia    | ph_mega_lotto_645     |            45 |       462 |                55 |                             0.51 |                           0.07 |                     6.86 |                 0.2079 |                    0.317 |                  0.013 |                 -0.316 |
| AU     | Anglo-Pacific     | au_weekday_windfall   |            45 |      2290 |              1241 |                             1.65 |                           0.62 |                     2.67 |                 0.1808 |                    0.293 |                  0.072 |                  0.026 |
| PH     | East & SE Asia    | ph_super_lotto_649    |            49 |       461 |                31 |                             0.71 |                           0.06 |                    12.33 |                 0.1801 |                  nan     |                nan     |                nan     |
| FR     | Europe            | fr_loto               |            49 |      7708 |              4488 |                             4.17 |                           1.31 |                     3.19 |                 0.1659 |                    0.595 |                  0.079 |                  0.014 |
| US     | Anglo-Pacific     | us_ma_mass_cash       |            35 |      5864 |              3006 |                             1.24 |                           0.69 |                     1.8  |                 0.1574 |                    0.597 |                 -0.168 |                 -0.111 |
| JP     | East & SE Asia    | jp_loto_6             |            43 |      2165 |              1546 |                             2.61 |                           1.27 |                     2.06 |                 0.1551 |                    0.585 |                  0.166 |                  0.094 |
| FR     | Europe            | fr_super_loto         |            49 |       116 |                59 |                             2.6  |                           0.91 |                     2.87 |                 0.1018 |                   -0.031 |                 -0.19  |                 -0.673 |
| BR     | Latin America     | br_quina              |            80 |      7192 |              2654 |                             3.57 |                           0.74 |                     4.83 |                 0.1014 |                    0.457 |                 -0.046 |                 -0.01  |
| CA     | Anglo-Pacific     | ca_lotto_649          |            49 |      3981 |              1935 |                             1.38 |                           0.68 |                     2.03 |                 0.1013 |                    0.278 |                 -0.233 |                  0.031 |
| CN     | East & SE Asia    | cn_dlt                |            35 |      2964 |              2439 |                             4.31 |                           3.74 |                     1.15 |                 0.0985 |                   -0.156 |                  0.038 |                 -0.038 |
| US     | Anglo-Pacific     | us_powerball          |            69 |      3897 |               382 |                             0.32 |                           0.09 |                     3.46 |                 0.0979 |                    0.158 |                  0.094 |                 -0.101 |
| FI     | Europe            | fi_lotto              |            40 |      2915 |              1573 |                             1.57 |                           0.78 |                     2.01 |                 0.0868 |                    0.242 |                 -0.251 |                 -0.041 |
| BR     | Latin America     | br_mega_sena          |            60 |      3099 |               666 |                             0.97 |                           0.28 |                     3.5  |                 0.0826 |                    0.25  |                 -0.054 |                 -0.075 |
| TR     | Europe            | tr_super_loto         |            60 |      1562 |               175 |                             0.21 |                           0.11 |                     1.83 |                 0.0809 |                   -0.057 |                 -0.179 |                 -0.058 |
| HK     | East & SE Asia    | hk_mark_six           |            49 |      4288 |              1309 |                             1.16 |                           0.38 |                     3.01 |                 0.0792 |                    0.498 |                  0.237 |                 -0.048 |
| ES     | Europe            | es_el_gordo_primitiva |            54 |       636 |                86 |                             0.34 |                           0.13 |                     2.72 |                 0.0682 |                    0.075 |                 -0.32  |                 -0.074 |

---

## Study 4 (Q5 `TRUE_NOVELTY`) — "Double Regressivity", PPP Burden & The Global Jackpot Tax Illusion

- **Income Inequality (Gini) vs. Weighted Payout Ratio (RTP) — All gross-sales economies (`n=25`):** Pearson $r = -0.54$ ($p = 0.00533$), Spearman $\rho = -0.519$ ($p = 0.00786$).
- **Pure-Lottery Core (excluding casino/VLT-blended monopolies, `n=20`):** Pearson $r = -0.52$ ($p = 0.01876$), Spearman $\rho = -0.351$ ($p = 0.12886$).
- **Pure-Lottery Core — Income Gini vs. Effective Post-Tax RTP (`n=20`):** Pearson $r = -0.653$ ($p = 0.00182$), Spearman $\rho = -0.636$ ($p = 0.00257$).
- **PPP Income Scaling (Pure-Lottery Core, `n=43`):** PPP GDP/capita correlates strongly with PPP lottery spend/capita ($\rho = 0.567$, $p = 7.3e-05$), while GDP share (`sales_pct_gdp`) is completely income-invariant ($\rho = 0.037$, $p = 0.8153$).

### The Tax & Annuity Illusion Across Global Record Jackpots (`jackpot_records.csv`, 192 Records across 63 Countries)

| iso2   |   n_records |   max_advertised_usd_M |   max_net_takehome_usd_M |   mean_haircut_pct |
|:-------|------------:|-----------------------:|-------------------------:|-------------------:|
| ES     |           7 |                 3132.3 |                   2928.7 |               15.2 |
| US     |          30 |                 2040   |                    628.5 |               68.1 |
| IT     |           6 |                  397   |                    317.6 |               13   |
| FR     |           4 |                  291   |                    291   |                0   |
| IE     |           2 |                  288   |                    288   |                0   |
| AT     |           3 |                  270.5 |                    270.5 |                0   |
| CH     |           3 |                  253.8 |                    165   |               35   |
| PT     |           3 |                  240.7 |                    192.6 |               20   |
| GB     |           8 |                  235   |                    235   |                0   |
| BR     |          12 |                  197.8 |                    197.8 |                0   |
| BE     |           3 |                  185.8 |                    185.8 |                0   |
| CZ     |           3 |                  135.6 |                    115.3 |                5   |
| DE     |           8 |                  135.6 |                    135.6 |                0   |
| AU     |           8 |                  131.4 |                    131.4 |                0   |
| NO     |           3 |                  130.5 |                    130.5 |                0   |
