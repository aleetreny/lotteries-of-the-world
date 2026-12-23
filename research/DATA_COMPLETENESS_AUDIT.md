# Lottery Atlas v1.0 — Data Completeness, Integrity & Zenodo Readiness Audit (`local_full`)

**Validation Gate Status:** **`PASS (0 hard failures)`**

## 1. Unified Relational Database Summary (24 Canonical Tables)

| Table | Rows |
| --- | ---: |
| `countries` | 225 |
| `operators` | 276 |
| `operator_financials` | 1,146 |
| `games` | 583 |
| `game_rule_regimes` | 812 |
| `historical_timeline` | 460 |
| `draws` | 3,049,139 |
| `prize_tiers` | 707 |
| `jackpot_records` | 192 |
| `civic_projects_funded` | 193 |
| `cultural_traditions_catalog` | 190 |
| `archival_media_manifest` | 343 |
| `macro_indicators_ppp` | 217 |
| `state_fiscal_capture` | 127 |
| `game_profitability_economics` | 225 |
| `draw_hardware_and_rng` | 262 |
| `participation_and_demographics` | 78 |
| `ticket_price_history` | 336 |
| `famous_cases_dossier` | 100 |
| `lottery_regulation_and_governance` | 152 |
| `unclaimed_prizes_and_payout_rules` | 72 |
| `macro_shock_longitudinal_panel` | 594 |
| `charity_and_postcode_lotteries` | 40 |
| `sources_manifest` | 1,939 |

## 2. Exhaustive Referential Integrity & Audit Gate Results

- **Distinct games with historical draw records:** **573** (out of 583 catalogued)
- **Distinct jurisdictions (ISO2 + INTL) with historical draw records:** **120**
- **Total draw records:** **3,049,139** (**3,033,354** primary non-shared event records)
- **Draws with audited non-placeholder `jackpot_winners` count:** **343,903** across **44** jurisdictions
- **Chronological draw span:** `1812-12-18` to `2026-12-22`
- **Economies with audited financials (`v_country_economics`):** **62** (**25** with >=80% observed prize-turnover coverage & realized weighted RTP)
- **State fiscal capture audit (`state_fiscal_capture`):** **82 sovereign nations/territories** + **45 US states** (**127** total)
- **Sovereign/territory country profiles (`entity_type='sovereign_or_territory'`):** **223** (`tax_regime_type='unknown'`: **0**, `has_national_lottery='none_known'`: **0**, `state_monopoly_model='unknown'`: **0**; plus explicit `INTL` supranational & `JG` World Bank Channel Islands aggregate rows)
- **Primary key uniqueness & non-null checks (24/24 tables):** **PASS**
- **Exhaustive foreign-key checks (42/42 declared FK edges across all 24 tables, ZERO exemptions):** **0 orphan violations**
- **Draws without matched `regime_id`:** **0**
- **Main-ball regime bound violations:** **0** | **Same-pool bonus overlaps:** **0**
- **Phantom draws (`za_daily_lotto_plus >= 2026-06-01`, `us_ga_cash_4` pre-2017 night):** **0**
- **Invented `1995-01-01` start dates on post-2020 regimes:** **0**
- **SHA-256 cross-tier license conflicts:** **0** | **`local://` or `vertexaisearch` URLs:** **0**
- **Raw source files verified by SHA-256:** **1939/1939** (missing: 0, mismatch: 0, unregistered on disk: 0, total raw size: **2760.63 MB**)

## 3. Zenodo Licensing & Provenance Breakdown

| tier               |   n_sources |   core_included |    total_records |
|:-------------------|------------:|----------------:|-----------------:|
| public_facts_only  |         751 |             714 |      1.13543e+06 |
| needs_review       |         623 |               0 |      2.45774e+06 |
| open_cc_by_sa      |         213 |             212 |   1657           |
| open_cc            |         203 |             203 | 300106           |
| open_public_domain |         148 |             148 | 163959           |
| open_odbl          |           1 |               0 |    250           |

## 4. Top 50 Historical Draw Archives

| game_id              | iso2   | game_name                              | mechanic_family   |   n_draws |   n_primary_draws |   n_draws_with_winners | first_draw_date   | last_draw_date   |   n_regimes_covered |
|:---------------------|:-------|:---------------------------------------|:------------------|----------:|------------------:|-----------------------:|:------------------|:-----------------|--------------------:|
| it_lotto_ruote       | IT     | Italian Gioco del Lotto (11 Ruote)     | regional_wheels   |    105915 |            105915 |                      0 | 1871-01-07        | 2026-12-19       |                   3 |
| us_or_pick_4         | US     | Oregon Pick 4                          | digits_draw       |     36969 |             36969 |                      0 | 2000-04-24        | 2026-12-21       |                   1 |
| mx_tris              | MX     | Tris                                   | digits_draw       |     34209 |             34209 |                      0 | 1996-07-20        | 2026-12-20       |                   2 |
| us_tristate_pick_3   | US     | Tri-State Pick 3 (NH/ME/VT)            | digits_draw       |     30250 |             30250 |                      0 | 1980-11-10        | 2026-12-22       |                   1 |
| us_tristate_pick_4   | US     | Tri-State Pick 4 (NH/ME/VT)            | digits_draw       |     28762 |             28762 |                      0 | 1985-09-03        | 2026-12-22       |                   1 |
| us_dc_dc_3           | US     | DC 3 (Lucky Numbers)                   | digits_draw       |     28625 |             28625 |                      0 | 1983-08-22        | 2026-12-21       |                   1 |
| us_dc_dc_4           | US     | DC 4                                   | digits_draw       |     28139 |             28139 |                      0 | 1985-03-25        | 2026-12-21       |                   1 |
| us_de_play_3         | US     | Delaware Play 3                        | digits_draw       |     27800 |             27800 |                      0 | 1978-01-24        | 2026-12-21       |                   1 |
| us_nj_pick_3         | US     | New Jersey Pick-3                      | digits_draw       |     27205 |             27205 |                      0 | 1975-05-22        | 2026-12-22       |                   1 |
| us_tx_pick_3         | US     | Texas Pick 3                           | digits_draw       |     26416 |             26416 |                      0 | 1993-10-25        | 2026-12-21       |                   1 |
| us_pa_pick_3         | US     | Pennsylvania Pick 3 (The Daily Number) | digits_draw       |     26275 |             26275 |                      0 | 1977-03-01        | 2026-12-21       |                   1 |
| us_de_play_4         | US     | Delaware Play 4                        | digits_draw       |     26198 |             26198 |                      0 | 1980-01-11        | 2026-12-21       |                   1 |
| us_ny_numbers        | US     | New York Numbers                       | digits_draw       |     25975 |             25975 |                      0 | 1980-09-02        | 2026-12-21       |                   1 |
| us_ga_cash_3         | US     | Georgia Cash 3                         | digits_draw       |     25772 |             25772 |                      0 | 1993-08-10        | 2026-12-22       |                   1 |
| us_nj_pick_4         | US     | New Jersey Pick-4                      | digits_draw       |     25244 |             25244 |                      0 | 1977-09-01        | 2026-12-22       |                   1 |
| us_ny_win4           | US     | New York Win 4                         | digits_draw       |     25152 |             25152 |                      0 | 1981-07-21        | 2026-12-21       |                   1 |
| us_mi_daily_3        | US     | Michigan Daily 3                       | digits_draw       |     25127 |             25127 |                      0 | 1984-09-01        | 2026-12-22       |                   1 |
| us_mi_daily_4        | US     | Michigan Daily 4                       | digits_draw       |     25127 |             25127 |                      0 | 1984-09-01        | 2026-12-22       |                   1 |
| lv_keno              | LV     | Latvia Keno 20/62 (Latvijas Loto)      | keno_style        |     24956 |             24956 |                      0 | 2001-01-08        | 2026-12-06       |                   1 |
| us_ma_numbers_game   | US     | Massachusetts The Numbers Game         | digits_draw       |     24570 |             24570 |                      0 | 1976-04-10        | 2026-12-21       |                   1 |
| us_va_pick_3         | US     | Virginia Pick 3                        | digits_draw       |     23827 |             23827 |                      0 | 1989-05-22        | 2026-12-21       |                   1 |
| us_pa_pick_4         | US     | Pennsylvania Pick 4 (Big 4)            | digits_draw       |     23764 |             23764 |                      0 | 1980-11-22        | 2026-12-21       |                   1 |
| us_ga_cash_4         | US     | Georgia Cash 4                         | digits_draw       |     23477 |             23477 |                      0 | 1997-04-06        | 2026-12-22       |                   1 |
| us_va_pick_4         | US     | Virginia Pick 4                        | digits_draw       |     23091 |             23091 |                      0 | 1991-09-30        | 2026-12-21       |                   1 |
| us_va_cash_pop       | US     | Virginia Cash Pop                      | matrix_draw       |     21486 |             21486 |                      0 | 2022-01-24        | 2026-12-22       |                   1 |
| us_ca_daily_3        | US     | California Daily 3                     | digits_draw       |     21480 |             21480 |                      0 | 1992-04-13        | 2026-12-21       |                   1 |
| us_fl_pick_3         | US     | Florida Pick 3                         | digits_draw       |     20903 |             20903 |                      0 | 1988-04-29        | 2026-12-21       |                   1 |
| us_tx_daily_4        | US     | Texas Daily 4                          | digits_draw       |     20356 |             20356 |                      0 | 2007-10-01        | 2026-12-21       |                   1 |
| us_ct_play_3         | US     | Connecticut Play3                      | digits_draw       |     19846 |             19846 |                      0 | 1998-07-03        | 2026-12-21       |                   1 |
| us_ct_play_4         | US     | Connecticut Play4                      | digits_draw       |     19846 |             19846 |                      0 | 1998-07-03        | 2026-12-21       |                   1 |
| us_fl_pick_4         | US     | Florida Pick 4                         | digits_draw       |     19745 |             19745 |                      0 | 1991-07-04        | 2026-12-21       |                   1 |
| us_oh_pick_3         | US     | Ohio Pick 3                            | digits_draw       |     19663 |             19663 |                      0 | 1998-01-01        | 2026-12-22       |                   1 |
| us_oh_pick_4         | US     | Ohio Pick 4                            | digits_draw       |     19663 |             19663 |                      0 | 1998-01-01        | 2026-12-22       |                   1 |
| us_ky_pick_3         | US     | Kentucky Pick 3                        | digits_draw       |     19636 |             19636 |                      0 | 1998-07-04        | 2026-12-21       |                   1 |
| us_ky_pick_4         | US     | Kentucky Pick 4                        | digits_draw       |     19635 |             19635 |                      0 | 1998-07-04        | 2026-12-21       |                   1 |
| fr_keno              | FR     | FDJ Keno                               | keno_style        |     19547 |             19547 |                      0 | 1993-09-16        | 2026-12-21       |                   2 |
| us_tn_cash_3         | US     | Tennessee Cash 3                       | digits_draw       |     19052 |             19052 |                      0 | 2004-03-01        | 2026-12-21       |                   1 |
| fi_keno              | FI     | Finnish Keno 20/70 (Veikkaus)          | keno_style        |     18686 |             18686 |                  13618 | 2002-04-22        | 2026-12-22       |                   1 |
| us_tn_cash_4         | US     | Tennessee Cash 4                       | digits_draw       |     18639 |             18639 |                      0 | 2005-04-18        | 2026-12-21       |                   1 |
| us_mo_pick_3         | US     | Missouri Pick 3                        | digits_draw       |     18574 |             18574 |                      0 | 1998-07-04        | 2026-12-21       |                   1 |
| us_ia_pick_3         | US     | Iowa Pick 3                            | digits_draw       |     18495 |             10836 |                      0 | 1998-07-13        | 2026-12-21       |                   1 |
| nz_keno              | NZ     | New Zealand Keno 20/80 (Lotto NZ)      | keno_style        |     18455 |             18455 |                      0 | 2014-01-15        | 2026-12-22       |                   1 |
| us_mo_pick_4         | US     | Missouri Pick 4                        | digits_draw       |     18447 |             18447 |                      0 | 1998-11-09        | 2026-12-21       |                   1 |
| us_va_cash_5         | US     | Virginia Cash 5 with EZ Match          | matrix_draw       |     18365 |             18365 |                      0 | 1993-02-05        | 2026-12-21       |                   3 |
| us_md_pick_3         | US     | Maryland Pick 3                        | digits_draw       |     17666 |             17666 |                      0 | 1976-07-29        | 2026-12-21       |                   1 |
| us_tx_all_or_nothing | US     | Texas All or Nothing                   | matrix_draw       |     17621 |             17621 |                      0 | 2012-09-10        | 2026-12-21       |                   1 |
| pl_multi_multi       | PL     | Polish Multi Multi 20/80               | keno_style        |     17221 |             17221 |                      0 | 1996-03-18        | 2026-12-21       |                   1 |
| us_ia_pick_4         | US     | Iowa Pick 4                            | digits_draw       |     16583 |             10832 |                      0 | 2003-09-21        | 2026-12-21       |                   1 |
| us_sc_pick_3         | US     | South Carolina Pick 3                  | digits_draw       |     16384 |             16384 |                      0 | 2002-03-07        | 2026-12-21       |                   1 |
| us_il_pick_3         | US     | Illinois Pick 3                        | digits_draw       |     16345 |             16345 |                      0 | 1982-01-01        | 2026-12-21       |                   1 |
