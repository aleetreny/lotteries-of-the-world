# Lottery Atlas — Wave 1 + Wave 2 + Wave 3 Data Completeness, Integrity & Zenodo Readiness Audit

## 1. Unified Relational Database Summary (`data/db/lottery_atlas.duckdb` — 20 Canonical Tables)

| Table | Rows |
| --- | ---: |
| `countries` | 224 |
| `operators` | 257 |
| `operator_financials` | 843 |
| `games` | 404 |
| `game_rule_regimes` | 609 |
| `historical_timeline` | 391 |
| `draws` | 2,146,357 |
| `prize_tiers` | 483 |
| `jackpot_records` | 192 |
| `civic_projects_funded` | 100 |
| `cultural_traditions_catalog` | 124 |
| `archival_media_manifest` | 201 |
| `macro_indicators_ppp` | 217 |
| `state_fiscal_capture` | 97 |
| `game_profitability_economics` | 162 |
| `draw_hardware_and_rng` | 152 |
| `participation_and_demographics` | 67 |
| `ticket_price_history` | 242 |
| `famous_cases_dossier` | 76 |
| `sources_manifest` | 1,061 |

## 2. Coverage & Referential Integrity Checks

- **Distinct games with historical draw records:** **385** (out of 404 catalogued)
- **Distinct jurisdictions (ISO2 + INTL) with historical draw records:** **78**
- **Draws with verified `jackpot_winners` count:** **238,066** across **25** jurisdictions
- **Chronological draw span:** `1812-12-18` to `2026-12-22` (**215 years**)
- **Economies with audited financials (`v_country_economics`):** **61** (**24** with verified total prizes paid & weighted RTP)
- **State fiscal capture audit (`state_fiscal_capture`):** **52 sovereign nations/territories** + **45 US states** (**97** total jurisdictions)
- **Game-by-game & category profitability (`game_profitability_economics`):** **162** audited entries
- **Hardware & RNG registry (`draw_hardware_and_rng`):** **152** games (151 lottery games + UK NS&I `gb_premium_bonds` ERNIE 5 QRNG benchmark)
- **Open archival media (`archival_media_manifest`):** **201** Wikimedia Commons open-license images
- **Countries with `tax_regime_type = 'unknown'`:** **4/223** (`state_monopoly_model = 'unknown'`: **0/223**)
- **Orphan `draws.game_id` not in `games`:** 0
- **Orphan `games.operator_id` not in `operators`:** 0
- **Orphan `operator_financials.operator_id` not in `operators`:** 0
- **Orphan `games.iso2` not in `countries`:** 0
- **Orphan Wave-3 FKs (`gp_op=0`, `gp_game=0`, `tph_game=0`, `hw_game=0`, `fc_game=0`):** 0
- **Draws without matched `regime_id`:** 0
- **Raw source files verified by SHA-256:** **1061/1061** matching (missing on disk: 0, total raw size: **827.27 MB**)

## 3. Zenodo Licensing & Provenance Breakdown

| tier               |   n_sources |    total_records |
|:-------------------|------------:|-----------------:|
| public_facts_only  |         668 |      1.86846e+06 |
| open_cc            |         298 | 352632           |
| open_public_domain |          95 | 110571           |

## 4. Top 50 Historical Draw Archives Collected

| game_id               | iso2   | game_name                                        | mechanic_family   |   n_draws |   n_draws_with_winners | first_draw_date   | last_draw_date   |   n_regimes_covered |
|:----------------------|:-------|:-------------------------------------------------|:------------------|----------:|-----------------------:|:------------------|:-----------------|--------------------:|
| it_lotto_ruote        | IT     | Italian Gioco del Lotto (11 Ruote)               | regional_wheels   |    105915 |                      0 | 1871-01-07        | 2026-12-19       |                   3 |
| mx_tris               | MX     | Tris                                             | digits_draw       |     34209 |                      0 | 1996-07-20        | 2026-12-20       |                   2 |
| us_ga_cash_4          | US     | Georgia Cash 4                                   | digits_draw       |     29353 |                      0 | 1997-04-06        | 2026-12-21       |                   1 |
| us_tx_pick_3          | US     | Texas Pick 3                                     | digits_draw       |     26416 |                      0 | 1993-10-25        | 2026-12-21       |                   1 |
| us_pa_pick_3          | US     | Pennsylvania Pick 3 (The Daily Number)           | digits_draw       |     26251 |                      0 | 1977-03-01        | 2026-12-21       |                   1 |
| us_ny_numbers         | US     | New York Numbers                                 | digits_draw       |     25975 |                      0 | 1980-09-02        | 2026-12-21       |                   1 |
| us_ga_cash_3          | US     | Georgia Cash 3                                   | digits_draw       |     25764 |                      0 | 1993-08-10        | 2026-12-21       |                   1 |
| us_ny_win4            | US     | New York Win 4                                   | digits_draw       |     25152 |                      0 | 1981-07-21        | 2026-12-21       |                   1 |
| lv_keno               | LV     | Latvia Keno 20/62 (Latvijas Loto)                | keno_style        |     24956 |                      0 | 2001-01-08        | 2026-12-06       |                   1 |
| us_ma_numbers_game    | US     | Massachusetts The Numbers Game                   | digits_draw       |     24570 |                      0 | 1976-04-10        | 2026-12-21       |                   1 |
| us_va_pick_3          | US     | Virginia Pick 3                                  | digits_draw       |     23827 |                      0 | 1989-05-22        | 2026-12-21       |                   1 |
| us_pa_pick_4          | US     | Pennsylvania Pick 4 (Big 4)                      | digits_draw       |     23741 |                      0 | 1980-11-22        | 2026-12-21       |                   1 |
| us_va_pick_4          | US     | Virginia Pick 4                                  | digits_draw       |     23091 |                      0 | 1991-09-30        | 2026-12-21       |                   1 |
| us_va_cash_pop        | US     | Virginia Cash Pop                                | matrix_draw       |     21486 |                      0 | 2022-01-24        | 2026-12-22       |                   1 |
| us_ca_daily_3         | US     | California Daily 3                               | digits_draw       |     21480 |                      0 | 1992-04-13        | 2026-12-21       |                   1 |
| us_fl_pick_3          | US     | Florida Pick 3                                   | digits_draw       |     20903 |                      0 | 1988-04-29        | 2026-12-21       |                   1 |
| us_tx_daily_4         | US     | Texas Daily 4                                    | digits_draw       |     20356 |                      0 | 2007-10-01        | 2026-12-21       |                   1 |
| us_fl_pick_4          | US     | Florida Pick 4                                   | digits_draw       |     19745 |                      0 | 1991-07-04        | 2026-12-21       |                   1 |
| us_oh_pick_3          | US     | Ohio Pick 3                                      | digits_draw       |     19658 |                      0 | 1998-01-01        | 2026-12-21       |                   1 |
| us_oh_pick_4          | US     | Ohio Pick 4                                      | digits_draw       |     19658 |                      0 | 1998-01-01        | 2026-12-21       |                   1 |
| fr_keno               | FR     | FDJ Keno                                         | keno_style        |     19547 |                      0 | 1993-09-16        | 2026-12-21       |                   2 |
| fi_keno               | FI     | Finnish Keno 20/70 (Veikkaus)                    | keno_style        |     18686 |                  13618 | 2002-04-22        | 2026-12-22       |                   1 |
| nz_keno               | NZ     | New Zealand Keno 20/80 (Lotto NZ)                | keno_style        |     18455 |                      0 | 2014-01-15        | 2026-12-22       |                   1 |
| us_va_cash_5          | US     | Virginia Cash 5 with EZ Match                    | matrix_draw       |     18365 |                      0 | 1993-02-05        | 2026-12-21       |                   3 |
| us_md_pick_3          | US     | Maryland Pick 3                                  | digits_draw       |     17666 |                      0 | 1976-07-29        | 2026-12-21       |                   1 |
| us_tx_all_or_nothing  | US     | Texas All or Nothing                             | matrix_draw       |     17621 |                      0 | 2012-09-10        | 2026-12-21       |                   1 |
| pl_multi_multi        | PL     | Polish Multi Multi 20/80                         | keno_style        |     17221 |                      0 | 1996-03-18        | 2026-12-21       |                   1 |
| us_nj_pick_3          | US     | New Jersey Pick-3                                | digits_draw       |     16936 |                      0 | 1979-01-02        | 2026-12-21       |                   1 |
| us_il_pick_3          | US     | Illinois Pick 3                                  | digits_draw       |     16345 |                      0 | 1982-01-01        | 2026-12-21       |                   1 |
| us_il_lucky_day_lotto | US     | Illinois Lucky Day Lotto (formerly Little Lotto) | matrix_draw       |     16321 |                      0 | 1988-06-01        | 2026-12-21       |                   4 |
| ci_loto_bonheur_5_90  | CI     | Côte d'Ivoire Loto Bonheur (5/90)                | matrix_draw       |     16243 |                      0 | 2020-10-05        | 2026-12-22       |                   1 |
| us_nj_pick_4          | US     | New Jersey Pick-4                                | digits_draw       |     16095 |                      0 | 1977-09-01        | 2026-12-21       |                   1 |
| us_il_pick_4          | US     | Illinois Pick 4                                  | digits_draw       |     15677 |                      0 | 1982-02-16        | 2026-12-21       |                   1 |
| us_md_pick_4          | US     | Maryland Pick 4                                  | digits_draw       |     15453 |                      0 | 1983-04-08        | 2026-12-21       |                   1 |
| ru_gosloto_6_45       | RU     | Russia Sportloto 6/45 (Gosloto)                  | matrix_draw       |     14985 |                      0 | 2020-01-01        | 2026-12-22       |                   1 |
| us_ny_pick10          | US     | New York Pick 10                                 | keno_style        |     14543 |                      0 | 1987-01-12        | 2026-12-21       |                   1 |
| gr_extra_5            | GR     | Greece OPAP Extra 5 (5/35)                       | matrix_draw       |     14464 |                      0 | 2002-11-25        | 2026-12-22       |                   1 |
| lt_keno               | LT     | Lithuania Keno Loto (20/60)                      | keno_style        |     14210 |                      0 | 2000-01-03        | 2026-12-01       |                   1 |
| us_nc_pick_3          | US     | North Carolina Pick 3                            | digits_draw       |     14071 |                      0 | 2006-10-06        | 2026-12-21       |                   1 |
| us_pa_pick_5          | US     | Pennsylvania Pick 5 (Quinto)                     | digits_draw       |     13380 |                      0 | 2008-08-26        | 2026-12-21       |                   1 |
| us_in_daily_3         | US     | Indiana Daily 3                                  | digits_draw       |     13314 |                      0 | 1990-07-02        | 2026-12-21       |                   1 |
| us_in_daily_4         | US     | Indiana Daily 4                                  | digits_draw       |     13314 |                      0 | 1990-07-02        | 2026-12-21       |                   1 |
| us_mn_pick_3          | US     | Minnesota Pick 3                                 | digits_draw       |     13274 |                      0 | 1990-08-14        | 2026-12-21       |                   1 |
| ca_quebec_banco       | CA     | Québec Banco                                     | keno_style        |     13105 |                      0 | 1989-09-15        | 2026-12-18       |                   1 |
| us_wi_supercash       | US     | Wisconsin SuperCash!                             | matrix_draw       |     13103 |                      0 | 1991-02-04        | 2026-12-21       |                   2 |
| us_ny_take5           | US     | New York Take 5                                  | matrix_draw       |     12802 |                      0 | 1992-01-17        | 2026-12-21       |                   1 |
| us_fl_fantasy_5       | US     | Florida Fantasy 5                                | matrix_draw       |     12602 |                      0 | 1995-01-02        | 2026-12-21       |                   2 |
| mx_chispazo           | MX     | Chispazo                                         | matrix_draw       |     12446 |                      0 | 1999-01-05        | 2026-12-20       |                   2 |
| us_nc_pick_4          | US     | North Carolina Pick 4                            | digits_draw       |     12235 |                      0 | 2009-04-17        | 2026-12-21       |                   1 |
| us_ca_fantasy_5       | US     | California Fantasy 5                             | matrix_draw       |     12016 |                      0 | 1992-02-04        | 2026-12-21       |                   1 |
