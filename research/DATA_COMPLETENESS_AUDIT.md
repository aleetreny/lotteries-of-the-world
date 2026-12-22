# Lottery Atlas — Wave 1 + Wave 2 Data Completeness, Integrity & Zenodo Readiness Audit

## 1. Unified Relational Database Summary (`data/db/lottery_atlas.duckdb` — 14 Core Tables)

| Table | Rows |
| --- | ---: |
| `countries` | 224 |
| `operators` | 257 |
| `operator_financials` | 843 |
| `games` | 281 |
| `game_rule_regimes` | 455 |
| `historical_timeline` | 391 |
| `draws` | 1,194,051 |
| `prize_tiers` | 483 |
| `jackpot_records` | 192 |
| `civic_projects_funded` | 100 |
| `cultural_traditions_catalog` | 124 |
| `archival_media_manifest` | 144 |
| `macro_indicators_ppp` | 217 |
| `sources_manifest` | 732 |

## 2. Coverage & Referential Integrity Checks

- **Distinct games with historical draw records:** **260** (out of 281 catalogued)
- **Distinct jurisdictions (ISO2 + INTL) with historical draw records:** **76**
- **Draws with verified `jackpot_winners` count:** **168,292** across **21** jurisdictions
- **Chronological draw span:** `1812-12-18` to `2026-12-22` (**215 years**)
- **Economies with audited financials:** **61** (**24** with verified total prizes paid & weighted RTP)
- **Countries with `tax_regime_type = 'unknown'`:** **4/223** (`state_monopoly_model = 'unknown'`: **0/223**)
- **Orphan `draws.game_id` not in `games`:** 0
- **Orphan `games.operator_id` not in `operators`:** 0
- **Orphan `operator_financials.operator_id` not in `operators`:** 0
- **Orphan `games.iso2` not in `countries`:** 0
- **Draws without matched `regime_id`:** 0
- **Raw source files verified by SHA-256:** **732/732** matching (missing on disk: 0, total raw size: **330.83 MB**)

## 3. Zenodo Licensing & Provenance Breakdown

| tier               |   n_sources |    total_records |
|:-------------------|------------:|-----------------:|
| public_facts_only  |         482 |      1.05595e+06 |
| open_cc            |         190 | 184646           |
| open_public_domain |          60 | 109962           |

## 4. Top 50 Historical Draw Archives Collected

| game_id              | iso2   | game_name                                      | mechanic_family       |   n_draws |   n_draws_with_winners | first_draw_date   | last_draw_date   |   n_regimes_covered |
|:---------------------|:-------|:-----------------------------------------------|:----------------------|----------:|-----------------------:|:------------------|:-----------------|--------------------:|
| it_lotto_ruote       | IT     | Italian Gioco del Lotto (11 Ruote)             | regional_wheels       |    105915 |                      0 | 1871-01-07        | 2026-12-19       |                   3 |
| mx_tris              | MX     | Tris                                           | digits_draw           |     34209 |                      0 | 1996-07-20        | 2026-12-20       |                   2 |
| us_ny_numbers        | US     | New York Numbers                               | digits_draw           |     25975 |                      0 | 1980-09-02        | 2026-12-21       |                   1 |
| us_ny_win4           | US     | New York Win 4                                 | digits_draw           |     25152 |                      0 | 1981-07-21        | 2026-12-21       |                   1 |
| lv_keno              | LV     | Latvia Keno 20/62 (Latvijas Loto)              | keno_style            |     24957 |                      0 | 2001-01-08        | 2026-12-06       |                   1 |
| us_ma_numbers_game   | US     | Massachusetts The Numbers Game                 | digits_draw           |     24570 |                      0 | 1976-04-10        | 2026-12-21       |                   1 |
| us_va_pick_3         | US     | Virginia Pick 3                                | digits_draw           |     23827 |                      0 | 1989-05-22        | 2026-12-21       |                   1 |
| us_va_pick_4         | US     | Virginia Pick 4                                | digits_draw           |     23091 |                      0 | 1991-09-30        | 2026-12-21       |                   1 |
| us_va_cash_pop       | US     | Virginia Cash Pop                              | matrix_draw           |     21486 |                      0 | 2022-01-24        | 2026-12-22       |                   1 |
| us_fl_pick_3         | US     | Florida Pick 3                                 | digits_draw           |     20903 |                      0 | 1988-04-29        | 2026-12-21       |                   1 |
| us_fl_pick_4         | US     | Florida Pick 4                                 | digits_draw           |     19745 |                      0 | 1991-07-04        | 2026-12-21       |                   1 |
| fr_keno              | FR     | FDJ Keno                                       | keno_style            |     19547 |                      0 | 1993-09-16        | 2026-12-21       |                   2 |
| us_va_cash_5         | US     | Virginia Cash 5 with EZ Match                  | matrix_draw           |     18365 |                      0 | 1993-02-05        | 2026-12-21       |                   3 |
| us_pa_pick_3         | US     | Pennsylvania Pick 3 (The Daily Number)         | digits_draw           |     17538 |                      0 | 1977-03-01        | 2026-12-21       |                   1 |
| pl_multi_multi       | PL     | Polish Multi Multi 20/80                       | keno_style            |     17221 |                      0 | 1996-03-18        | 2026-12-21       |                   1 |
| ci_loto_bonheur_5_90 | CI     | Côte d'Ivoire Loto Bonheur (5/90)              | matrix_draw           |     16243 |                      0 | 2020-10-05        | 2026-12-22       |                   1 |
| ru_gosloto_6_45      | RU     | Russia Sportloto 6/45 (Gosloto)                | matrix_draw           |     14985 |                      0 | 2020-01-01        | 2026-12-22       |                   1 |
| us_ny_pick10         | US     | New York Pick 10                               | keno_style            |     14543 |                      0 | 1987-01-12        | 2026-12-21       |                   1 |
| us_nc_pick_3         | US     | North Carolina Pick 3                          | digits_draw           |     14071 |                      0 | 2006-10-06        | 2026-12-21       |                   1 |
| us_ny_take5          | US     | New York Take 5                                | matrix_draw           |     12802 |                      0 | 1992-01-17        | 2026-12-21       |                   1 |
| us_fl_fantasy_5      | US     | Florida Fantasy 5                              | matrix_draw           |     12602 |                      0 | 1995-01-02        | 2026-12-21       |                   2 |
| mx_chispazo          | MX     | Chispazo                                       | matrix_draw           |     12446 |                      0 | 1999-01-05        | 2026-12-20       |                   2 |
| us_nc_pick_4         | US     | North Carolina Pick 4                          | digits_draw           |     12235 |                      0 | 2009-04-17        | 2026-12-21       |                   1 |
| us_ca_fantasy_5      | US     | California Fantasy 5                           | matrix_draw           |     12016 |                      0 | 1992-02-04        | 2026-12-21       |                   1 |
| us_pa_cash_5         | US     | Pennsylvania Cash 5                            | matrix_draw           |     11273 |                      0 | 1992-04-23        | 2026-12-21       |                   2 |
| us_ga_fantasy_5      | US     | Georgia Fantasy 5                              | matrix_draw           |     11186 |                      0 | 1994-11-18        | 2026-12-21       |                   3 |
| hu_keno              | HU     | Hungarian Keno 20/80                           | keno_style            |     10593 |                      0 | 1996-03-18        | 2026-12-21       |                   1 |
| us_nj_cash_5         | US     | Jersey Cash 5                                  | matrix_draw           |     10551 |                      0 | 1992-10-07        | 2026-12-21       |                   4 |
| es_once_cupon        | ES     | ONCE Cupón (Cupón Diario, Cuponazo & Sueldazo) | passive_raffle_ticket |     10276 |                      0 | 1996-06-03        | 2026-12-21       |                   1 |
| au_cash_3            | AU     | Lotterywest Cash 3                             | digits_draw           |     10270 |                      0 | 1998-11-09        | 2026-12-22       |                   1 |
| sk_loto              | SK     | Slovakia TIPOS LOTO 6/49                       | matrix_plus_bonus     |      9816 |                      0 | 1957-04-28        | 2026-12-20       |                   2 |
| es_bonoloto          | ES     | BonoLoto                                       | matrix_plus_bonus     |      9485 |                      0 | 1988-02-28        | 2026-12-21       |                   2 |
| ee_keno              | EE     | Estonia Keno 20/64 (Eesti Loto)                | keno_style            |      9477 |                      0 | 2014-01-01        | 2026-12-22       |                   1 |
| us_nc_cash_5         | US     | Carolina Cash 5                                | matrix_draw           |      9428 |                      0 | 2006-10-27        | 2026-12-21       |                   3 |
| us_tx_cash_five      | US     | Texas Cash Five                                | matrix_draw           |      8940 |                      0 | 1995-10-13        | 2026-12-21       |                   3 |
| cn_cwl_3d            | CN     | China Welfare Lottery 3D                       | digits_draw           |      8849 |                      0 | 2002-01-01        | 2026-12-21       |                   1 |
| lt_jega              | LT     | Lithuania Jėga 6/30                            | matrix_plus_bonus     |      8808 |                      0 | 1996-09-25        | 2026-12-21       |                   1 |
| us_ma_mass_cash      | US     | Massachusetts Mass Cash                        | matrix_draw           |      8378 |                   5864 | 1991-03-28        | 2026-12-21       |                   1 |
| us_mi_fantasy_5      | US     | Michigan Fantasy 5                             | matrix_draw           |      8124 |                      0 | 2004-09-12        | 2026-12-21       |                   1 |
| us_oh_rolling_cash_5 | US     | Ohio Rolling Cash 5                            | matrix_draw           |      7974 |                      0 | 2004-10-04        | 2026-12-21       |                   1 |
| cn_csl_pl3           | CN     | China Sports Lottery Arrange 3 (PaiLie 3)      | digits_draw           |      7816 |                      0 | 2004-11-14        | 2026-12-21       |                   1 |
| cn_csl_pl5           | CN     | China Sports Lottery Arrange 5 (PaiLie 5)      | digits_draw           |      7816 |                   7816 | 2004-11-14        | 2026-12-21       |                   1 |
| fr_loto              | FR     | FDJ Loto                                       | matrix_plus_bonus     |      7708 |                   7708 | 1976-05-19        | 2026-12-21       |                   2 |
| cz_sportka           | CZ     | Czech Sportka 6/49                             | matrix_plus_bonus     |      7694 |                      0 | 1994-01-09        | 2026-12-20       |                   1 |
| us_fl_pick_2         | US     | Florida Pick 2                                 | digits_draw           |      7590 |                      0 | 2016-08-01        | 2026-12-21       |                   1 |
| us_fl_pick_5         | US     | Florida Pick 5                                 | digits_draw           |      7590 |                      0 | 2016-08-01        | 2026-12-21       |                   1 |
| pl_mini_lotto        | PL     | Polish Mini Lotto 5/42                         | matrix_draw           |      7540 |                      0 | 1976-03-31        | 2026-12-21       |                   2 |
| pl_lotto             | PL     | Polish Lotto 6/49                              | matrix_draw           |      7446 |                   2448 | 1957-01-27        | 2026-12-19       |                   1 |
| se_lotto             | SE     | Swedish Lotto 7/35                             | matrix_plus_bonus     |      7222 |                      0 | 1980-09-06        | 2026-12-19       |                   4 |
| br_quina             | BR     | Quina                                          | matrix_draw           |      7192 |                   7192 | 1994-03-13        | 2026-12-21       |                   1 |
