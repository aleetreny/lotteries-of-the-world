# Lotteries of the World v2.0 — Four Hardened Cross-National Empirical Studies

Every table, sensitivity test, and regression below was computed reproducibly from `lottery_atlas.duckdb` following full pre-Zenodo audit remediation (zero non-disjoint bet menus, zero invented start dates, zero double-taxed Brazil RTP, strict `(game_id, regime_id)` unification excluding positive-only winner-reporting eras, and exact absorbed-leverage HC3 + game-clustered inference).

---

## Study 1 — The Global "Lottery Gini": Prize Concentration Across Single-Ticket National Lotteries

Prize-concentration coefficients computed across **92 eligible single-ticket games** (15 games excluded for non-disjoint bet menus or missing Tier-1 odds, logged in `lottery_gini_exclusions.csv`), explicitly separated by **`evidence_tier`**: **57 exact full-pool share tables** (`pool_share_sum >= 99.9%`), **20 exact fixed-prize tables** (`77` exact statutory tables total), **1 deterministic 100,000-ticket conditioned enumeration (`es_el_nino`, exact €14.000M prize pool)**, and **14 partial-pool rescaled approximations** (flagged in `evidence_tier = 'partial_rescaled_approx'` whenever covered pool-share sum `< 99.9%` because omitted lower-tier mass makes their Gini approximate). We separate **Winner-Gini** from **All-Ticket Gini** ($G_{\text{all}} = (1 - H) + H \cdot G_{\text{winner}}$).

### Most Egalitarian National Lotteries (Lowest All-Ticket Gini — Check `evidence_tier`)

| iso2   | game_id             | game_name                                       | mechanic_family       | evidence_tier                 |   top_tier_odds |   overall_hit_rate_pct |   winner_gini |   all_ticket_gini |
|:-------|:--------------------|:------------------------------------------------|:----------------------|:------------------------------|----------------:|-----------------------:|--------------:|------------------:|
| ES     | es_el_nino          | El Nino (Epiphany Extraordinary Lottery)        | passive_raffle_ticket | exact_conditioned_enumeration |          100000 |                36.709  |        0.4422 |           0.79522 |
| IL     | il_777              | Israel 777 (Mifal HaPayis)                      | keno_style            | exact_fixed_table             |           61640 |                34.8873 |        0.5499 |           0.84298 |
| INTL   | eu_eurodreams       | EuroDreams                                      | annuity_matrix        | exact_full_pool               |        19191900 |                21.4658 |        0.5765 |           0.90908 |
| LT     | lt_keno             | Lithuania Keno Loto (20/60)                     | keno_style            | exact_fixed_table             |          408074 |                20.5093 |        0.5749 |           0.91282 |
| MX     | mx_sorteo_mayor     | Sorteo Mayor                                    | passive_raffle_ticket | exact_fixed_table             |           60000 |                20.9383 |        0.6092 |           0.91817 |
| FR     | fr_loto             | FDJ Loto                                        | matrix_plus_bonus     | partial_rescaled_approx       |        19068840 |                16.7077 |        0.5776 |           0.92943 |
| EE     | ee_keno             | Estonia Keno 20/64 (Eesti Loto)                 | keno_style            | exact_fixed_table             |          819855 |                16.989  |        0.6073 |           0.93328 |
| LV     | lv_keno             | Latvia Keno 20/62 (Latvijas Loto)               | keno_style            | exact_fixed_table             |          581951 |                17.2368 |        0.6556 |           0.94064 |
| SK     | sk_keno_10          | Slovakia TIPOS KENO 10 (20/80)                  | keno_style            | exact_fixed_table             |         8911711 |                11.0451 |        0.5035 |           0.94516 |
| BR     | br_lotofacil        | Lotofacil                                       | matrix_draw           | partial_rescaled_approx       |         3268760 |                10.5889 |        0.4927 |           0.94628 |
| ES     | es_el_gordo_navidad | El Gordo de Navidad (Spanish Christmas Lottery) | passive_raffle_ticket | exact_full_pool               |          100000 |                15.304  |        0.6762 |           0.95044 |
| GB     | gb_thunderball      | UK National Lottery Thunderball                 | matrix_plus_bonus     | exact_full_pool               |         8060598 |                 8.0752 |        0.4057 |           0.95201 |
| BE     | be_keno             | Belgian Keno 20/70 (Loterie Nationale)          | keno_style            | exact_fixed_table             |         2147181 |                13.5441 |        0.6523 |           0.95291 |
| MX     | mx_melate           | Melate                                          | matrix_plus_bonus     | exact_full_pool               |        32468436 |                11.9044 |        0.6075 |           0.95327 |
| CY     | cy_lotto            | Cyprus Lotto (OPAP 6/49)                        | annuity_matrix        | exact_fixed_table             |        13983816 |                15.1016 |        0.6954 |           0.95399 |

### Most Top-Concentrated National Lotteries (Highest Winner-Gini — Check `evidence_tier`)

| iso2   | game_id               | game_name            | mechanic_family   | evidence_tier           |   top_tier_odds |   overall_hit_rate_pct |   winner_gini |   all_ticket_gini |
|:-------|:----------------------|:---------------------|:------------------|:------------------------|----------------:|-----------------------:|--------------:|------------------:|
| AR     | ar_quini_6            | Quini 6              | matrix_draw       | partial_rescaled_approx |         9366819 |                 0.1275 |        0.9606 |           0.99995 |
| TT     | tt_nlcb_lotto_plus    | NLCB Lotto Plus      | matrix_plus_bonus | exact_full_pool         |         3246320 |                 2.6371 |        0.9455 |           0.99856 |
| PE     | pe_la_tinka           | La Tinka             | matrix_plus_bonus | exact_full_pool         |        22957480 |                 2.4763 |        0.9305 |           0.99828 |
| MY     | my_sports_toto_655    | Power Toto 6/55      | matrix_draw       | exact_full_pool         |        28989675 |                 1.3329 |        0.9253 |           0.999   |
| MY     | my_sports_toto_658    | Supreme Toto 6/58    | matrix_draw       | exact_full_pool         |        40475358 |                 1.1419 |        0.9155 |           0.99903 |
| GR     | gr_tzoker             | Greek Tzoker         | matrix_plus_bonus | exact_full_pool         |        24435180 |                 2.9293 |        0.9075 |           0.99729 |
| BR     | br_quina              | Quina                | matrix_draw       | exact_full_pool         |        24040016 |                 2.9259 |        0.8919 |           0.99684 |
| VN     | vn_vietlott_power_655 | Vietlott Power 6/55  | matrix_plus_bonus | exact_full_pool         |        28989675 |                 1.3329 |        0.8764 |           0.99835 |
| NZ     | nz_lotto_powerball    | Lotto NZ & Powerball | matrix_plus_bonus | exact_full_pool         |        53737320 |                 0.3911 |        0.8658 |           0.99948 |
| US     | us_powerball          | Powerball            | matrix_plus_bonus | exact_full_pool         |       292201338 |                 4.0214 |        0.8383 |           0.9935  |
| UY     | uy_5_de_oro           | 5 de Oro             | matrix_plus_bonus | exact_full_pool         |         1712304 |                 7.7472 |        0.83   |           0.98683 |
| CO     | co_baloto             | Baloto               | matrix_plus_bonus | exact_full_pool         |        15401568 |                 6.9533 |        0.8297 |           0.98816 |
| HK     | hk_mark_six           | Hong Kong Mark Six   | matrix_plus_bonus | partial_rescaled_approx |        13983816 |                 1.8638 |        0.8292 |           0.99682 |
| CA     | ca_lotto_649          | Lotto 6/49           | matrix_plus_bonus | exact_full_pool         |         5000000 |                15.1016 |        0.825  |           0.97357 |
| RO     | ro_loto_6_49          | Romania Loto 6/49    | matrix_draw       | exact_full_pool         |        13983816 |                 1.8638 |        0.8139 |           0.99653 |

### By Evidence Tier & Mechanic Family (Median Gini & Hit Rate)

| evidence_tier                 |   n_games |   median_hit_rate_pct |   median_winner_gini |   median_all_ticket_gini |
|:------------------------------|----------:|----------------------:|---------------------:|-------------------------:|
| exact_conditioned_enumeration |         1 |               36.709  |               0.4422 |                   0.7952 |
| exact_fixed_table             |        20 |               11.5225 |               0.6103 |                   0.9617 |
| exact_full_pool               |        57 |                3.0952 |               0.7432 |                   0.9909 |
| partial_rescaled_approx       |        14 |                4.9631 |               0.6415 |                   0.9815 |

| mechanic_family       |   n_games |   median_top_share_pct |   median_hit_rate_pct |   median_winner_gini |   median_all_ticket_gini |
|:----------------------|----------:|-----------------------:|----------------------:|---------------------:|-------------------------:|
| annuity_matrix        |         3 |                  29.71 |               15.1016 |               0.6321 |                   0.954  |
| digits_draw           |         5 |                  39.06 |                0.23   |               0.6033 |                   0.9991 |
| keno_style            |         7 |                  16.87 |               16.989  |               0.6073 |                   0.9406 |
| matrix_draw           |        17 |                  46.3  |                1.8638 |               0.7573 |                   0.9955 |
| matrix_plus_bonus     |        51 |                  39.33 |                3.8269 |               0.7211 |                   0.9882 |
| passive_raffle_ticket |         9 |                  28.57 |               11.3012 |               0.6762 |                   0.97   |

---

## Study 2 — Multi-Decade Matrix Lottery Odds Evolution (1960–2026 & Fixed 1990 Cohort)

Across **540 dated matrix rule regimes** spanning **298 matrix games** (strictly excluding passive raffles, hybrids such as `no_extra`, and undated regimes), exactly **119 multi-regime games** (accounting for **361 dated regimes**) underwent documented rule reforms:
- **Expanded harder (odds raised):** 83 games
- **Reduced easier (redesign / lower odds):** 19 games *(note: Argentina `ar_loto_plus` 0.04× reflects a top-prize event redefinition from matching 6/42 + 2/10 Jackpot balls to matching 6/46 while the extra ball became a multiplier)*
- **Unchanged jackpot odds across reforms:** 17 games

### Fixed 1990 Matrix Cohort Trajectory (Isolating Within-Game Escalation From Entry Composition)

|   year |   cohort_1990_n_active |   median_odds |    p75_odds |   mean_log10_odds |   pct_over_20m_odds |
|-------:|-----------------------:|--------------:|------------:|------------------:|--------------------:|
|   1990 |                     60 |   8.14506e+06 | 1.39838e+07 |             6.86  |                15   |
|   1995 |                     58 |   8.14506e+06 | 1.39838e+07 |             6.882 |                13.8 |
|   2000 |                     58 |   8.24637e+06 | 1.39838e+07 |             6.91  |                17.2 |
|   2005 |                     58 |   1.37164e+07 | 1.39838e+07 |             6.966 |                19   |
|   2010 |                     58 |   1.39838e+07 | 1.53809e+07 |             6.995 |                20.7 |
|   2015 |                     58 |   1.39838e+07 | 2.00361e+07 |             7.046 |                25.9 |
|   2020 |                     58 |   1.39838e+07 | 2.00361e+07 |             7.046 |                25.9 |
|   2026 |                     58 |   1.39838e+07 | 1.8051e+07  |             7.012 |                22.4 |

### All Active Dated Matrix Lotteries by Checkpoint (1960–2026)

|   year |   n_active_matrix_games |   median_odds |    p75_odds |    p90_odds |    max_odds |   pct_over_50m_odds |   pct_over_100m_odds |
|-------:|------------------------:|--------------:|------------:|------------:|------------:|--------------------:|---------------------:|
|   1960 |                       7 |   1.39838e+07 | 2.89665e+07 | 4.39493e+07 | 4.39493e+07 |                 0   |                  0   |
|   1970 |                      11 |   1.39838e+07 | 4.39493e+07 | 4.39493e+07 | 4.39493e+07 |                 0   |                  0   |
|   1980 |                      23 |   1.02955e+07 | 1.39838e+07 | 4.39493e+07 | 4.39493e+07 |                 0   |                  0   |
|   1990 |                      60 |   8.14506e+06 | 1.39838e+07 | 2.76394e+07 | 2.3606e+08  |                 1.7 |                  1.7 |
|   2000 |                     126 |   8.14506e+06 | 1.39838e+07 | 4.26828e+07 | 6.22615e+08 |                 5.6 |                  2.4 |
|   2005 |                     160 |   8.14506e+06 | 1.39838e+07 | 4.39493e+07 | 6.22615e+08 |                 5   |                  3.1 |
|   2010 |                     201 |   8.14506e+06 | 1.53809e+07 | 4.39493e+07 | 6.22615e+08 |                 4.5 |                  2.5 |
|   2015 |                     231 |   8.14506e+06 | 2.03585e+07 | 4.39493e+07 | 6.22615e+08 |                 6.1 |                  3   |
|   2020 |                     258 |   8.14506e+06 | 2.03585e+07 | 4.39493e+07 | 6.22615e+08 |                 6.6 |                  3.5 |
|   2026 |                     282 |   6.41049e+06 | 1.91611e+07 | 4.39493e+07 | 6.22615e+08 |                 6.7 |                  4.3 |

### Top 15 Steepest Matrix Escalations

| game_id            | iso2   | country_name_en               | region   | game_name                                          |   n_regimes |   first_year |   latest_regime_year | initial_matrix   | latest_matrix   |   initial_odds |   latest_odds |   odds_multiplier |   delta_log10_odds | direction       |
|:-------------------|:-------|:------------------------------|:---------|:---------------------------------------------------|------------:|-------------:|---------------------:|:-----------------|:----------------|---------------:|--------------:|------------------:|-------------------:|:----------------|
| tr_sayisal_loto    | TR     | Turkiye                       | Asia     | Turkey Çılgın Sayısal Loto (formerly Sayısal Loto) |           2 |         1996 |                 2020 | 6/49             | 6/90            |       13983816 |     622614630 |            44.524 |              1.649 | expanded_harder |
| ar_quini_6         | AR     | Argentina                     | Americas | Quini 6                                            |           4 |         1988 |                 2000 | 6/30             | 6/46            |         593775 |       9366819 |            15.775 |              1.198 | expanded_harder |
| nz_lotto_powerball | NZ     | New Zealand                   | Oceania  | Lotto NZ & Powerball                               |           4 |         1987 |                 2026 | 6/40             | 6/40+1/14       |        3838380 |      53737320 |            14     |              1.146 | expanded_harder |
| us_ma_megabucks    | US     | United States                 | Americas | Massachusetts Megabucks                            |           5 |         1982 |                 2023 | 6/30             | 6/44            |         593775 |       7059052 |            11.888 |              1.075 | expanded_harder |
| pe_la_tinka        | PE     | Peru                          | Americas | La Tinka                                           |           9 |         1994 |                 2026 | 6/36             | 6/53            |        1947792 |      22957480 |            11.786 |              1.071 | expanded_harder |
| de_lotto_6aus49    | DE     | Germany                       | Europe   | German Lotto 6aus49                                |           2 |         1955 |                 1991 | 6/49             | 6/49+1/10       |       13983816 |     139838160 |            10     |              1     | expanded_harder |
| es_la_primitiva    | ES     | Spain                         | Europe   | La Primitiva                                       |           3 |         1985 |                 2012 | 6/49             | 6/49+2/49       |       13983816 |     139838160 |            10     |              1     | expanded_harder |
| mx_melate          | MX     | Mexico                        | Americas | Melate                                             |           5 |         1984 |                 2007 | 6/39             | 6/56            |        3262623 |      32468436 |             9.952 |              0.998 | expanded_harder |
| ch_swiss_lotto     | CH     | Switzerland                   | Europe   | Swiss Lotto                                        |           4 |         1970 |                 2013 | 6/40             | 6/42+1/6        |        3838380 |      31474716 |             8.2   |              0.914 | expanded_harder |
| au_oz_lotto        | AU     | Australia                     | Oceania  | Oz Lotto                                           |           3 |         1994 |                 2022 | 6/45             | 7/47            |        8145060 |      62891499 |             7.721 |              0.888 | expanded_harder |
| hk_mark_six        | HK     | Hong Kong SAR, China          | Asia     | Hong Kong Mark Six                                 |           6 |         1976 |                 2002 | 6/36             | 6/49            |        1947792 |      13983816 |             7.179 |              0.856 | expanded_harder |
| is_lotto           | IS     | Iceland                       | Europe   | Iceland Lottó (Íslensk Getspá)                     |           5 |         1986 |                 2025 | 5/32             | 5/45            |         201376 |       1221759 |             6.067 |              0.783 | expanded_harder |
| us_mega_millions   | US     | United States                 | Americas | Mega Millions                                      |           7 |         1996 |                 2025 | 5/50+1/25        | 5/70+1/24       |       52969000 |     290472336 |             5.484 |              0.739 | expanded_harder |
| us_powerball       | US     | United States                 | Americas | Powerball                                          |           7 |         1992 |                 2015 | 5/45+1/45        | 5/69+1/26       |       54979155 |     292201338 |             5.315 |              0.725 | expanded_harder |
| eu_vikinglotto     | INTL   | Supranational / Multi-Country | Global   | Vikinglotto                                        |           4 |         1993 |                 2021 | 6/48             | 6/48+1/5        |       12271512 |      61357560 |             5     |              0.699 | expanded_harder |

---

## Study 3 — Cross-Cultural "Conscious Selection" & Winner Crowding (Strict Unified Single-Regime Sample)

Starting from `221,445` primary matrix draws (`N >= 35`, `5 <= k <= 7`, excluding placeholder zeros and selective positive-only reporting eras `us_nj_pick_6 < 2015-03-09` and `pl_lotto < 2014-02-01`), both the per-game table and pooled fixed-effects models share the **exact same unified `(game_id, regime_id)` sample**: **76 single-regime games** totaling **`166,483` all-draw observations** (`166,482` after absorbing singleton `(game_id, regime_id, draw_year)` cells) and **`49,687` positive-winner draws** (`49,674` after singleton removal; each regime has `>= 100` draws & `>= 25` winning draws; strict calendar domain `1 <= x <= 31`). We estimate within-`(game_id, regime_id, draw_year)` fixed-effects models for BOTH **zero-inclusive $\ln(1 + \text{winners})$** and **positive-only $\ln(\text{winners} \mid w \ge 1)$**, reporting exact full-dummy absorbed-leverage HC3 AND game-clustered p-values (`—` denotes undefined cluster SE when a sphere contains only 1 game). *(Caution: spheres with `< 5` eligible games lack statistical power for cluster-level cultural generalization; single-country spheres are labeled explicitly.)*

### Pooled Within-FE Results by Cultural Region / Country

| cultural_sphere   |   n_games |   n_countries |   n_all_draws_fe |   n_winning_draws_fe |   beta_cal_all_log1p |   p_cal_all_hc3 | p_cal_all_cluster   |   beta_cal_pos_logw |   pos_mult_0_to_100pct |   p_cal_pos_hc3 | p_cal_pos_cluster   |
|:------------------|----------:|--------------:|-----------------:|---------------------:|---------------------:|----------------:|:--------------------|--------------------:|-----------------------:|----------------:|:--------------------|
| Anglo-Pacific     |        20 |             4 |            49627 |                12552 |               0.1976 |       6.81e-117 | 0.0012              |              0.3687 |                   1.45 |        6.11e-51 | 0.0004              |
| Latin America     |         8 |             5 |            23391 |                 4487 |               0.1901 |       1.23e-50  | 0.0312              |              0.3672 |                   1.44 |        5.91e-19 | 0.0012              |
| Europe            |        32 |            19 |            71669 |                21418 |               0.1797 |       2.45e-104 | 0.0039              |              0.326  |                   1.39 |        1.74e-52 | 0.0279              |
| East & SE Asia    |        11 |             7 |            16298 |                 7958 |               0.2374 |       3.04e-24  | 0.0182              |              0.2957 |                   1.34 |        3.55e-11 | 0.0516              |
| South Africa (ZA) |         4 |             1 |             5113 |                 3118 |               0.1689 |       4.68e-05  | 0.0782              |              0.1613 |                   1.18 |        0.0148   | 0.2323              |
| Israel (IL)       |         1 |             1 |              384 |                  141 |               0.4193 |       0.0025    | —                   |              0.1351 |                   1.14 |        0.4789   | —                   |

- **East & SE Asia Direct Auspicious-8 vs. Tetraphobic-4 Contrast (positive FE, full HC3):** $\hat{\beta}_8 - \hat{\beta}_4 = 0.1899$ (SE = `0.08`, two-sided $p = 0.0177$).

### Per-Game Within-Single-Regime Calendar-Number (`1–31`) Sharing Ratios (Top 20)

| iso2   | cultural_sphere   | game_id             | regime_id               |   main_pool_n |   n_draws |   n_winning_draws |   calendar_sharing_ratio |   spearman_rho_cal_all | ols_beta_frac_cal_cond   |
|:-------|:------------------|:--------------------|:------------------------|--------------:|----------:|------------------:|-------------------------:|-----------------------:|:-------------------------|
| AU     | Anglo-Pacific     | au_saturday_lotto   | au_saturday_lotto_r02   |            45 |      1466 |              1456 |                     1.81 |                 0.2494 | 0.881                    |
| PH     | East & SE Asia    | ph_lotto_642        | ph_lotto_642_r01        |            42 |       459 |                66 |                    12.79 |                 0.23   | 0.139                    |
| GB     | Europe            | gb_lotto            | gb_lotto_r01            |            49 |      2065 |              1591 |                     2.29 |                 0.2242 | 0.779                    |
| IL     | Israel (IL)       | il_lotto            | il_lotto_r06            |            45 |       384 |               141 |                     2.95 |                 0.2167 | 0.168                    |
| FR     | Europe            | fr_loto             | fr_loto_r01             |            49 |      4858 |              3911 |                     3.48 |                 0.2116 | 0.989                    |
| PH     | East & SE Asia    | ph_mega_lotto_645   | ph_mega_lotto_645_r01   |            45 |       462 |                55 |                     6.86 |                 0.2079 | 0.316                    |
| AR     | Latin America     | ar_quini_6          | ar_quini_6_r04          |            46 |      2470 |               304 |                     8.54 |                 0.207  | 0.299                    |
| US     | Anglo-Pacific     | us_ma_megabucks     | us_ma_megabucks_r03     |            42 |      1887 |               227 |                     6.96 |                 0.1926 | 0.506                    |
| AU     | Anglo-Pacific     | au_weekday_windfall | au_weekday_windfall_r01 |            45 |      1884 |              1062 |                     2.64 |                 0.1853 | 0.519                    |
| PH     | East & SE Asia    | ph_super_lotto_649  | ph_super_lotto_649_r01  |            49 |       461 |                31 |                    12.33 |                 0.1801 | —                        |
| SG     | East & SE Asia    | sg_toto             | sg_toto_r02             |            45 |      1796 |              1134 |                     2.81 |                 0.1793 | 0.635                    |
| US     | Anglo-Pacific     | us_ma_mass_cash     | us_ma_mass_cash_r01     |            35 |      5864 |              3006 |                     1.8  |                 0.1574 | 0.62                     |
| JP     | East & SE Asia    | jp_loto_6           | jp_loto_6_r01           |            43 |      2165 |              1546 |                     2.06 |                 0.1551 | 0.549                    |
| CA     | Anglo-Pacific     | ca_lotto_649        | ca_lotto_649_r01        |            49 |      1645 |              1104 |                     1.99 |                 0.1442 | 0.381                    |
| BE     | Europe            | be_lotto            | be_lotto_r02            |            45 |      1576 |               521 |                     2.37 |                 0.1362 | 0.244                    |
| US     | Anglo-Pacific     | us_pa_cash_5        | us_pa_cash_5_r02        |            43 |      6895 |              1760 |                     2.2  |                 0.1354 | 0.201                    |
| FI     | Europe            | fi_lotto            | fi_lotto_r05            |            39 |      1329 |               744 |                     1.83 |                 0.1345 | 0.446                    |
| CL     | Latin America     | cl_polla_loto       | cl_polla_loto_r03       |            41 |       494 |                37 |                     6.01 |                 0.1287 | 0.048                    |
| US     | Anglo-Pacific     | us_nj_cash_5        | us_nj_cash_5_r04        |            45 |      2361 |               464 |                     2.45 |                 0.112  | 0.259                    |
| US     | Anglo-Pacific     | us_ga_fantasy_5     | us_ga_fantasy_5_r02     |            39 |      4417 |              1502 |                     1.64 |                 0.1075 | 0.234                    |

---

## Study 4 — Ecological Payout-Inequality Exploration & The Global Jackpot Haircut

*Note: Cross-country ecological associations below are exploratory and cannot establish household incidence. Realized weighted RTP strictly requires $\ge 80\%$ observed prize-turnover coverage (excluding nominal-assumed RTP countries), and Brazil (`BR`) is stored on its audited gross pre-IRRF basis (`42.11%`) to prevent double taxation.*

- **Pure-Lottery Observed Realized Gross RTP vs. Income Gini (`n=15`):** Pearson $r = -0.487$ ($p = 0.06586$), Spearman $\rho = -0.268$ ($p = 0.33444$).
  - *Leave-one-out sensitivity excluding Brazil (`n=14`):* Pearson $r = -0.311$ ($p = 0.27854$), Spearman $\rho = -0.099$ ($p = 0.73659$).
- **Pure-Lottery Top-Rate Statutory Post-Tax Scenario RTP vs. Income Gini (`n=15`):** Pearson $r = -0.574$ ($p = 0.02511$), Spearman $\rho = -0.546$ ($p = 0.03507$); *excluding Brazil (`n=14`):* $r = -0.362$ ($p = 0.20335$).
- **PPP Income Scaling (Pure-Lottery Gross Core, `n=38`):** PPP GDP/capita correlates positively with PPP lottery spend/capita (Spearman $\rho = 0.526$, $p = 0.000686$), while no statistically significant association is detected with `sales_pct_gdp` ($\rho = 0.147$, $p = 0.3786$; non-rejection does not establish exact invariance).

### Tax & Annuity Haircuts Across Single-Jackpot Records (Excl. Multi-Series National Pools like *El Gordo*)

| iso2   |   n_records |   max_advertised_usd_M |   max_net_takehome_usd_M |   mean_haircut_pct |
|:-------|------------:|-----------------------:|-------------------------:|-------------------:|
| US     |          30 |                 2040   |                    628.5 |               68.1 |
| IT     |           6 |                  397   |                    317.6 |               13   |
| FR     |           4 |                  291   |                    291   |                0   |
| IE     |           2 |                  288   |                    288   |                0   |
| AT     |           3 |                  270.5 |                    270.5 |                0   |
| CH     |           3 |                  253.8 |                    165   |               35   |
| PT     |           3 |                  240.7 |                    192.6 |               20   |
| GB     |           8 |                  235   |                    235   |                0   |
| ES     |           6 |                  223   |                    178.4 |               16.7 |
| BR     |          12 |                  197.8 |                    197.8 |                0   |
| BE     |           3 |                  185.8 |                    185.8 |                0   |
| CZ     |           3 |                  135.6 |                    115.3 |                5   |
| DE     |           8 |                  135.6 |                    135.6 |                0   |
| AU     |           8 |                  131.4 |                    131.4 |                0   |
| DK     |           3 |                  130.5 |                    130.5 |                0   |
