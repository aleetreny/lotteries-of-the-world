# Lottery Atlas — Data Completeness, Integrity & Zenodo Readiness Audit

## 1. Unified Relational Database Summary (`data/db/lottery_atlas.duckdb`)

| Table | Rows |
| --- | ---: |
| `countries` | 224 |
| `operators` | 256 |
| `operator_financials` | 766 |
| `games` | 220 |
| `game_rule_regimes` | 338 |
| `historical_timeline` | 391 |
| `draws` | 612,146 |
| `sources_manifest` | 243 |

## 2. Draw Archive Coverage & Integrity Checks

- **Distinct games with historical draw records:** 166
- **Distinct jurisdictions (ISO2 + INTL) with historical draw records:** 47
- **Chronological draw span:** `1812-12-18` to `2026-12-22`
- **Orphan `draws.game_id` not in `games`:** 0
- **Orphan `games.iso2` not in `countries`:** 0
- **Draws without matched `regime_id`:** 0
- **Raw source files verified by SHA-256:** 243/243 matching (missing on disk: 0, total raw size: 123.94 MB)

## 3. Zenodo Licensing & Provenance Breakdown

| tier               |   n_sources |   total_records |
|:-------------------|------------:|----------------:|
| public_facts_only  |         171 |          475805 |
| open_cc            |          49 |          171568 |
| open_public_domain |          23 |          108004 |

## 4. Top Historical Draw Archives Collected

| game_id            | iso2   | game_name                                 | mechanic_family       |   n_draws | first_draw_date   | last_draw_date   |   n_regimes_covered |
|:-------------------|:-------|:------------------------------------------|:----------------------|----------:|:------------------|:-----------------|--------------------:|
| it_lotto_ruote     | IT     | Italian Gioco del Lotto (11 Ruote)        | regional_wheels       |     77704 | 1939-01-07        | 2026-12-19       |                   2 |
| mx_tris            | MX     | Tris                                      | digits_draw           |     34209 | 1996-07-20        | 2026-12-20       |                   2 |
| us_ny_numbers      | US     | New York Numbers                          | digits_draw           |     25975 | 1980-09-02        | 2026-12-21       |                   1 |
| us_ny_win4         | US     | New York Win 4                            | digits_draw           |     25152 | 1981-07-21        | 2026-12-21       |                   1 |
| fr_keno            | FR     | FDJ Keno                                  | keno_style            |     19547 | 1993-09-16        | 2026-12-21       |                   2 |
| pl_multi_multi     | PL     | Polish Multi Multi 20/80                  | keno_style            |     17221 | 1996-03-18        | 2026-12-21       |                   1 |
| us_ny_pick10       | US     | New York Pick 10                          | keno_style            |     14543 | 1987-01-12        | 2026-12-21       |                   1 |
| us_ny_take5        | US     | New York Take 5                           | matrix_draw           |     12802 | 1992-01-17        | 2026-12-21       |                   1 |
| mx_chispazo        | MX     | Chispazo                                  | matrix_draw           |     12446 | 1999-01-05        | 2026-12-20       |                   2 |
| hu_keno            | HU     | Hungarian Keno 20/80                      | keno_style            |     10593 | 1996-03-18        | 2026-12-21       |                   1 |
| es_bonoloto        | ES     | BonoLoto                                  | matrix_plus_bonus     |      9485 | 1988-02-28        | 2026-12-21       |                   2 |
| us_tx_cash_five    | US     | Texas Cash Five                           | matrix_draw           |      8940 | 1995-10-13        | 2026-12-21       |                   3 |
| cn_cwl_3d          | CN     | China Welfare Lottery 3D                  | digits_draw           |      8849 | 2002-01-01        | 2026-12-21       |                   1 |
| cn_csl_pl3         | CN     | China Sports Lottery Arrange 3 (PaiLie 3) | digits_draw           |      7816 | 2004-11-14        | 2026-12-21       |                   1 |
| cn_csl_pl5         | CN     | China Sports Lottery Arrange 5 (PaiLie 5) | digits_draw           |      7816 | 2004-11-14        | 2026-12-21       |                   1 |
| fr_loto            | FR     | FDJ Loto                                  | matrix_plus_bonus     |      7708 | 1976-05-19        | 2026-12-21       |                   2 |
| pl_mini_lotto      | PL     | Polish Mini Lotto 5/42                    | matrix_draw           |      7540 | 1976-03-31        | 2026-12-21       |                   2 |
| pl_lotto           | PL     | Polish Lotto 6/49                         | matrix_draw           |      7446 | 1957-01-27        | 2026-12-19       |                   1 |
| br_quina           | BR     | Quina                                     | matrix_draw           |      7192 | 1994-03-13        | 2026-12-21       |                   1 |
| my_magnum_4d       | MY     | Magnum 4D                                 | digits_draw           |      6807 | 1985-04-25        | 2026-08-30       |                   1 |
| ar_quini_6         | AR     | Quini 6                                   | matrix_draw           |      6640 | 2010-07-11        | 2026-09-09       |                   1 |
| br_loteria_federal | BR     | Loteria Federal                           | passive_raffle_ticket |      6109 | 1962-09-15        | 2026-12-19       |                   1 |
| br_dupla_sena      | BR     | Dupla Sena                                | matrix_draw           |      6094 | 2001-11-06        | 2026-12-21       |                   1 |
| tw_daily_cash_539  | TW     | Taiwan Daily Cash 539                     | matrix_draw           |      6051 | 2007-01-01        | 2026-12-21       |                   1 |
| sg_4d              | SG     | Singapore Pools 4D                        | digits_draw           |      5577 | 1986-05-31        | 2026-12-20       |                   1 |
| de_lotto_6aus49    | DE     | German Lotto 6aus49                       | matrix_plus_bonus     |      5074 | 1955-10-09        | 2026-12-19       |                   2 |
| pr_pega_3          | PR     | Pega 3 (Puerto Rico)                      | digits_draw           |      5000 | 2018-06-15        | 2026-12-21       |                   1 |
| pr_pega_2          | PR     | Pega 2 (Puerto Rico)                      | digits_draw           |      4993 | 2018-06-15        | 2026-12-21       |                   1 |
| pr_pega_4          | PR     | Pega 4 (Puerto Rico)                      | digits_draw           |      4846 | 2018-11-14        | 2026-12-21       |                   1 |
| il_lotto           | IL     | Israel Lotto (Mifal HaPayis)              | matrix_plus_bonus     |      4571 | 1968-09-03        | 2026-12-19       |                   9 |
| ca_lotto_649       | CA     | Lotto 6/49                                | matrix_plus_bonus     |      4477 | 1982-06-12        | 2026-12-16       |                   4 |
| hk_mark_six        | HK     | Hong Kong Mark Six                        | matrix_plus_bonus     |      4356 | 1993-01-05        | 2026-06-25       |                   3 |
| it_superenalotto   | IT     | SuperEnalotto                             | matrix_plus_bonus     |      4322 | 1997-12-03        | 2026-12-19       |                   2 |
| mx_melate          | MX     | Melate                                    | matrix_plus_bonus     |      4307 | 1984-08-19        | 2026-12-20       |                   5 |
| ph_3d_swertres     | PH     | PCSO 3D Lotto (Swertres)                  | digits_draw           |      4296 | 2022-08-01        | 2026-07-20       |                   1 |
| ph_2d_ez2          | PH     | PCSO 2D Lotto (EZ2)                       | digits_draw           |      4295 | 2022-08-01        | 2026-07-20       |                   1 |
| es_la_primitiva    | ES     | La Primitiva                              | matrix_plus_bonus     |      4231 | 1985-10-17        | 2026-12-21       |                   3 |
| ua_loto_maxima     | UA     | Ukraine Loto Maxima (5/45)                | matrix_draw           |      4051 | 2011-07-05        | 2026-12-21       |                   1 |
| gb_thunderball     | GB     | UK National Lottery Thunderball           | matrix_plus_bonus     |      4029 | 1999-06-12        | 2026-12-19       |                   2 |
| us_powerball       | US     | Powerball                                 | matrix_plus_bonus     |      3897 | 1992-04-22        | 2026-12-21       |                   7 |
