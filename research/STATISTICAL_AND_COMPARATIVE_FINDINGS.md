# Lottery Atlas v1.0 — Global Statistical, Economic & Comparative Findings

Generated reproducibly from `lottery_atlas.duckdb` covering **3,049,139 draw records** (**3,033,346** primary non-shared event records) across **573 games** in **120 jurisdictions** (`1812-12-18` to `2026-12-22`), **223 sovereign states & territories** (plus `INTL` & `JG` aggregate rows), **276 operators**, **1146 operator-year financial records**, **583 catalogued games**, **812 rule regimes**, and **460 timeline milestones** (`-205`–`2026` historical + 1 scheduled 2028 event).

---

## 1. Are National Lottery Draws Uniform? (760 Primary Regime-Segmented Tests)

Every game (including passive-raffle ending digits `terminaciones`) is strictly segmented by `game_rule_regimes` (including all 15 pre-Zenodo audit regime splits across South Africa, Ireland, Arizona, Portugal, Belgium, Illinois, Nebraska, Malta, and Paraguay; note Malta and Paraguay split dates are empirically localized pending official bulletin dates) and restricted to `is_primary_record = TRUE` (excluding shared multi-jurisdiction copies). We apply Joe's (1993) exact finite-population without-replacement variance factor $(N-1)/(N-k)$ (asymptotic $\chi^2$ survival probability; stratified 8-block exact $df=32$ for `jp_bingo_5`; length-86 television-format conditioning disclosed for `ru_russian_lotto_r01`) and control false discoveries using **Benjamini–Hochberg FDR** ($\alpha = 0.05$) separately across main, bonus, sum-of-balls, and lag-1 families.

### Headline Randomness Audit (All Four Test Families & Calibration Caveats Disclosed)
- **Main-ball / passive-digit regimes tested ($n \ge 20$):** **760** across **554 games** covering **3,032,783** of **3,033,346** primary draws (`563` untested primary draws: 183 in regimes with `< 20` draws; 202 ticket-only draws with empty `main_numbers`; 178 excluded out-of-regime / stopping-rule lengths).
- **Asymptotic $\chi^2$ calibration flags:** `41` main regimes and `6` bonus regimes have `min_expected_cell_count < 5` (flagged via `chi2_asymptotic_valid = FALSE` in `draw_statistics`).
- **Main nominal $p < 0.05$:** **65/760** (8.6%; note residual excess over 5% after excluding the top anomalies warrants caution regarding multi-regime dependence and archive heterogeneity).
- **Main BH-FDR ($q < 0.05$):** **13/760** (`ca_ontario_daily_keno_r01`, `lt_jega_r01`, `lv_keno_r01`, `ci_loto_bonheur_5_90_r01`, `cn_dlt_r01`, `ua_keno_r01`, `ca_quebec_banco_r01`, `au_super_66_r01`, `us_az_fantasy_5_r01`, `br_lotofacil_r01`, `nl_lotto_r02`, `tw_4_star_r01`, `de_spiel_77_r01`).
- **Independent bonus-ball drums tested:** **113** regimes → **5** nominal $p < 0.05$, **0/113 rejecting after BH-FDR ($q < 0.05$)** (following quarantine of the truncated Argentina `w3a_ar_loto_plus` regex field).
- **Sum-of-balls hypergeometric mean test:** **72/733** nominal $p < 0.05$, **3/733 surviving BH-FDR ($q < 0.05$)** (disclosed in full below).
- **Temporal independence (Lag-1 repeat test on transformed arrays):** **26/577** nominal $p < 0.05$ (4.5%), **0/577 surviving BH-FDR ($q < 0.05$)**.

### Top 18 Lowest Main-Uniformity $p$-Values

| game_id               | regime_id                 | iso2   | analysis_type        |   n_draws | main_range         |   main_chi2_exact |   main_df |   main_p_value |   main_q_value_fdr | reject_uniform_fdr_05   |   hottest_ball |   hottest_z |   coldest_ball |   coldest_z |
|:----------------------|:--------------------------|:-------|:---------------------|----------:|:-------------------|------------------:|----------:|---------------:|-------------------:|:------------------------|---------------:|------------:|---------------:|------------:|
| ca_ontario_daily_keno | ca_ontario_daily_keno_r01 | CA     | matrix_balls         |      9185 | 1-70               |          357.486  |        69 |       1.62e-40 |           1.23e-37 | True                    |             36 |       5.029 |             69 |      -4.649 |
| lt_jega               | lt_jega_r01               | LT     | matrix_balls         |      8808 | 1-30               |          180.772  |        29 |       7.23e-24 |           2.75e-21 | True                    |             21 |       3.82  |             16 |      -3.958 |
| lv_keno               | lv_keno_r01               | LV     | matrix_balls         |     24956 | 1-62               |          215.733  |        61 |       3.78e-19 |           9.58e-17 | True                    |             48 |       5.074 |             46 |      -3.552 |
| ci_loto_bonheur_5_90  | ci_loto_bonheur_5_90_r01  | CI     | matrix_balls         |     14858 | 1-90               |          220.627  |        89 |       3.61e-13 |           6.87e-11 | True                    |             88 |       5.034 |             84 |      -3.239 |
| cn_dlt                | cn_dlt_r01                | CN     | matrix_balls         |      2964 | 1-35               |           99.2485 |        34 |       2.64e-08 |           4.02e-06 | True                    |             29 |       4.439 |             16 |      -3.329 |
| ua_keno               | ua_keno_r01               | UA     | matrix_balls         |      9386 | 1-80               |          166.358  |        79 |       3.51e-08 |           4.45e-06 | True                    |             63 |       3.23  |             71 |      -3.564 |
| ca_quebec_banco       | ca_quebec_banco_r01       | CA     | matrix_balls         |     13105 | 1-70               |          149.286  |        69 |       7.52e-08 |           8.16e-06 | True                    |             37 |       3.475 |             65 |      -3.912 |
| au_super_66           | au_super_66_r01           | AU     | matrix_balls         |      2094 | 0-9                |           39.9303 |         9 |       7.82e-06 |           0.0007   | True                    |              1 |       3.349 |              8 |      -3.462 |
| us_az_fantasy_5       | us_az_fantasy_5_r01       | US     | matrix_balls         |      3941 | 1-35               |           70.8947 |        34 |       0.00021  |           0.0178   | True                    |              8 |       2.549 |             19 |      -3.778 |
| br_lotofacil          | br_lotofacil_r01          | BR     | matrix_balls         |      3860 | 1-25               |           55.0342 |        24 |       0.00031  |           0.0225   | True                    |             20 |       2.924 |             16 |      -3.417 |
| nl_lotto              | nl_lotto_r02              | NL     | matrix_balls         |       586 | 1-45               |           83.1888 |        44 |       0.00033  |           0.0225   | True                    |             39 |       3.508 |             10 |      -2.933 |
| tw_4_star             | tw_4_star_r01             | TW     | matrix_balls         |      6817 | 0-9                |           30.5375 |         9 |       0.00036  |           0.0225   | True                    |              3 |       3.052 |              0 |      -2.64  |
| de_spiel_77           | de_spiel_77_r01           | DE     | matrix_balls         |      3553 | 0-9                |           29.0897 |         9 |       0.00063  |           0.0366   | True                    |              6 |       1.773 |              2 |      -3.405 |
| us_wv_cash_25         | us_wv_cash_25_r01         | US     | matrix_balls         |      5419 | 1-25               |           51.169  |        24 |       0.001    |           0.0544   | False                   |             18 |       2.972 |             17 |      -3.135 |
| se_lotto              | se_lotto_r04              | SE     | matrix_balls         |      5680 | 1-35               |           62.8265 |        34 |       0.00189  |           0.0958   | False                   |             28 |       2.621 |             11 |      -2.919 |
| fi_lotto              | fi_lotto_r03              | FI     | matrix_balls         |       275 | 1-37               |           64.4659 |        36 |       0.00247  |           0.1171   | False                   |              3 |       3.537 |             28 |      -2.468 |
| br_mega_sena          | br_mega_sena_r01          | BR     | matrix_balls         |      3099 | 1-60               |           93.6245 |        59 |       0.00275  |           0.1231   | False                   |             10 |       3.299 |             26 |      -3.587 |
| th_glo_lottery        | th_glo_lottery_r01        | TH     | passive_ending_digit |       495 | 0-9 (ending digit) |           24.697  |         9 |       0.00333  |           0.1332   | False                   |              7 |       2.472 |              9 |      -3.671 |

### Top 10 Lowest Independent Bonus-Drum $p$-Values (0 BH-FDR Rejections)

| game_id           | regime_id             | iso2   |   bonus_n_draws |   bonus_pick_m |   bonus_pool_b |   bonus_chi2_exact |   bonus_p_value |   bonus_q_value_fdr | reject_bonus_uniform_fdr_05   |
|:------------------|:----------------------|:-------|----------------:|---------------:|---------------:|-------------------:|----------------:|--------------------:|:------------------------------|
| eu_euromillions   | eu_euromillions_r02   | INTL   |             562 |              2 |             11 |            20.4172 |         0.02554 |              0.9302 | False                         |
| pr_revancha_x2    | pr_revancha_x2_r01    | PR     |             241 |              1 |             15 |            25.3278 |         0.03147 |              0.9302 | False                         |
| ca_daily_grand    | ca_daily_grand_r01    | CA     |            1060 |              1 |              7 |            13.6415 |         0.03391 |              0.9302 | False                         |
| za_powerball_plus | za_powerball_plus_r03 | ZA     |              58 |              1 |             16 |            25.8621 |         0.0395  |              0.9302 | False                         |
| ar_loto_plus      | ar_loto_plus_r01      | AR     |            1392 |              2 |             10 |            17.0625 |         0.04775 |              0.9302 | False                         |
| lv_latloto_5_38   | lv_latloto_5_38_r01   | LV     |             216 |              1 |             10 |            15.8519 |         0.07004 |              0.9302 | False                         |
| us_powerball      | us_powerball_r04      | US     |             350 |              1 |             42 |            54.16   |         0.08172 |              0.9302 | False                         |
| us_mega_millions  | us_mega_millions_r01  | US     |             172 |              1 |             25 |            33.5233 |         0.09351 |              0.9302 | False                         |
| es_bonoloto       | es_bonoloto_r02       | ES     |            8512 |              1 |             10 |            14.5296 |         0.10469 |              0.9302 | False                         |
| vi_super_lotto    | vi_super_lotto_r01    | VI     |              31 |              1 |             10 |            14.4839 |         0.10612 |              0.9302 | False                         |

### Sum-of-Balls BH-FDR Rejections (3 Regimes at $q < 0.05$)

| game_id        | regime_id          | iso2   |   n_draws |   sum_obs_mean |   sum_theo_mean |   sum_mean_z |   sum_mean_p |   sum_q_value_fdr |
|:---------------|:-------------------|:-------|----------:|---------------:|----------------:|-------------:|-------------:|------------------:|
| it_lotto_ruote | it_lotto_ruote_r01 | IT     |     38731 |        229.266 |           227.5 |        6.121 |     9.31e-10 |          6.82e-07 |
| fi_lotto       | fi_lotto_r03       | FI     |       275 |        124.051 |           133   |       -5.755 |     8.67e-09 |          3.18e-06 |
| cn_dlt         | cn_dlt_r01         | CN     |      2964 |         91.67  |            90   |        4.287 |     1.81e-05 |          0.0044   |

*(Note: single-source sum-of-balls rejections such as `it_lotto_ruote_r01` [1939–2005 historical manual-urn era] and `fi_lotto_r03` [1980–1986] require independent historical corroboration before physical interpretation.)*

---

## 2. Standout Empirical & Historical Cases

### Case 1 — China Sports Lottery Super Lotto (`cn_dlt`, Daletou 5/35): Confirmation of a Historical Rack-5 Anomaly (2007–2013)

This historical front-drum anomaly was first deposited on Zenodo by **Mingjie Zhang (`lottery.fateaudit.com`, Oct 2026, `doi:10.5281/zenodo.23578009`)**, who also proved its non-exploitability after takeout. Cross-checking `17500.cn` against `datachart.500.com` (`962/962` draws, 0 mismatches through Draw `13101`, `2013-08-31`) confirms the Rack-5 (`29–35`) enrichment:

- **Pre-September 2013 (`2007-05-30` to `2013-08-31`, $n = 962$ draws through Draw `13101`):** Finite-population $\chi^2_{34} = 283.51$ (**$p = 3.91e-41$**). Rack 5 (`29–35`) totals `1,342` appearances vs. `962.0` expected (**exact hypergeometric $z = +14.58$, exact tail $p = 3.81 \times 10^{-45}$**), with individual Rack-5 ball counts ~+38% to +74% above the mean of balls `01–28` and zero overlap between `01–28` and `29–35`.
- **Post-September 2013 (`2013-09-02` to `2026-12-21`, $n = 2002$ draws):** Finite-population $\chi^2_{34} = 35.14$ (**$p = 0.4139$ — consistent with uniformity for 13 straight years**).
- **Internal Controls (Exact Matched Window `2007-05-30..2013-08-31`):** Over the exact same `962` draws, `cn_dlt`'s separate `2/12` back drum ($p = 0.3089$) and sister game `cn_ssq` 6/33 over the exact matched date window ($n = 961, p = 0.7146$) show no departure from uniformity.

| 7-Ball Rack (`5×7 = 35`) | 2007–2013 Count | 2007–2013 Obs/Exp | 2013–2026 Count | 2013–2026 Obs/Exp |
| :--- | ---: | ---: | ---: | ---: |
| Balls `01–07` | 848 | **0.881×** | 2,132 | 1.065× |
| Balls `08–14` | 882 | **0.917×** | 1,959 | 0.979× |
| Balls `15–21` | 777 | **0.808×** | 2,016 | 1.007× |
| Balls `22–28` | 961 | **0.999×** | 1,942 | 0.970× |
| Balls `29–35` | 1,342 | **1.395×** | 1,961 | 0.980× |

### Spain's El Gordo de Navidad (`1812–2026`, $n = 215$) — Ending Digits (Per-Regime + Mod-10 Invariant Sensitivity)
Each El Gordo ticket-space regime (`r01`–`r05`, all exact multiples of 10) is tested strictly separately in `draw_statistics`; because the ending digit mod 10 is invariant across multiples of 10, the pooled 215-year sensitivity yields $\chi^2_9 = 20.86$ ($p = 0.0133$ — not significant under multiple-testing control). Exactly 2 five-digit numbers repeated (`15640` in 1956 & 1978; `20297` in 1903 & 2006).

| regime_id               | first_draw_date   | last_draw_date   |   n_draws |   main_chi2_exact |   main_p_value |   main_q_value_fdr |
|:------------------------|:------------------|:-----------------|----------:|------------------:|---------------:|-------------------:|
| es_el_gordo_navidad_r01 | 1812-12-18        | 1969-12-22       |       158 |           17.8228 |        0.03729 |             0.4896 |
| es_el_gordo_navidad_r02 | 1970-12-22        | 2004-12-22       |        35 |            9.8571 |        0.36217 |             0.9024 |

|   ending_digit |   observed_count |   expected_count |   share_pct |   z_score |
|---------------:|-----------------:|-----------------:|------------:|----------:|
|              5 |               32 |             21.5 |       14.88 |     2.387 |
|              4 |               27 |             21.5 |       12.56 |     1.25  |
|              6 |               26 |             21.5 |       12.09 |     1.023 |
|              8 |               25 |             21.5 |       11.63 |     0.796 |
|              0 |               24 |             21.5 |       11.16 |     0.568 |
|              7 |               22 |             21.5 |       10.23 |     0.114 |
|              3 |               21 |             21.5 |        9.77 |    -0.114 |
|              9 |               16 |             21.5 |        7.44 |    -1.25  |
|              2 |               14 |             21.5 |        6.51 |    -1.705 |
|              1 |                8 |             21.5 |        3.72 |    -3.069 |

### Italy's Historical Gioco del Lotto (11 Regional Wheels, `1871–2026`, 105,915 Wheel Draws)

Every regional wheel passes BH-FDR uniformity across `1871–2026` ($p \in [0.0373, 0.9201]$). Isolating Milan during the 1995–1999 rigging window ($n = 312$) gives marginal $\chi^2_{89} = 75.75$ ($p = 0.8405$), showing that marginal ball-frequency tests alone cannot rule out selective per-draw manipulation.

| wheel   |   n_draws | span                   |   chi2_exact |   p_value |
|:--------|----------:|:-----------------------|-------------:|----------:|
| BA      |     10809 | 1874-05-02..2026-12-19 |       112.92 |    0.0443 |
| CA      |      7334 | 1939-07-08..2026-12-19 |       104.77 |    0.1215 |
| FI      |     10975 | 1871-01-07..2026-12-19 |        94.18 |    0.3333 |
| GE      |      7406 | 1939-07-08..2026-12-19 |        70.95 |    0.9201 |
| MI      |     10979 | 1871-01-07..2026-12-19 |       104.75 |    0.1216 |
| NA      |     10977 | 1871-01-07..2026-12-19 |        79.56 |    0.753  |
| PA      |     10955 | 1871-01-07..2026-12-19 |        75.95 |    0.8363 |
| RM      |     10980 | 1871-01-07..2026-12-19 |        77.2  |    0.8096 |
| RN      |      3543 | 2005-05-04..2026-12-19 |        94.81 |    0.3171 |
| TO      |     10978 | 1871-01-07..2026-12-19 |        98.37 |    0.2331 |
| VE      |     10979 | 1871-01-07..2026-12-19 |       114.18 |    0.0373 |

---

## 3. Global Comparative Economics (Single-Basis Gross Sales, Observed RTP >= 80% Coverage)

Umbrella aggregate entities are excluded (`is_aggregate_entity = FALSE`), Gross Sales and IFRS GGR reporters are strictly separated (including separate good-causes columns), `obs_rtp_pct` requires $\ge 80\%$ observed prize-turnover coverage, and Brazil is stored on its audited gross pre-IRRF basis (`42.11%`).

### Top 30 Markets by Annual Gross Lottery Sales (USD)

| iso2   | country_name_en      |   fiscal_year | scope   |   sales_usd_B | prizes_usd_B   | good_causes_usd_B   | obs_rtp_pct   |   top_tax_pct | scenario_post_tax_rtp_pct   | sales_pc_ppp   | sales_pct_gdp   | gini   |
|:-------|:---------------------|--------------:|:--------|--------------:|:---------------|:--------------------|:--------------|--------------:|:----------------------------|:---------------|:----------------|:-------|
| US     | United States        |          2024 | Blended |        104.68 | 70.17          | 29.66               | 67.0          |          37   | 42.2                        | 306.3          | 0.34            | 41.8   |
| CN     | China                |          2025 | Pure    |         87.34 | —              | 22.27               | —             |          20   | —                           | 131.4          | 0.448           | 36.0   |
| FR     | France               |          2024 | Pure    |         24.57 | 16.89          | 5.09                | 68.7          |           0   | 68.7                        | 465.1          | 0.727           | 31.8   |
| IT     | Italy                |          2024 | Pure    |         24.55 | 17.53          | 3.8                 | 71.4          |          20   | 57.1                        | 603.9          | 0.959           | 34.3   |
| PL     | Poland               |          2024 | Blended |         17.33 | 15.85          | 1.23                | 91.5          |          10   | 82.3                        | 908.5          | 1.664           | 28.5   |
| ES     | Spain                |          2025 | Pure    |         15.27 | 9.53           | 2.46                | 62.4          |          20   | 49.9                        | 479.5          | 0.8             | 33.4   |
| GB     | United Kingdom       |          2026 | Pure    |         10.45 | 5.89           | 2.22                | 56.3          |           0   | 56.3                        | 168.6          | 0.261           | 32.4   |
| SG     | Singapore            |          2025 | Blended |          9.72 | 7.23           | 2.18                | 74.4          |           0   | 74.4                        | 2628.6         | 1.609           | —      |
| DE     | Germany              |          2025 | Pure    |          9.38 | 4.52           | 3.73                | 48.2          |           0   | 48.2                        | 140.0          | 0.183           | 33.7   |
| VN     | Viet Nam             |          2025 | Pure    |          6.46 | —              | —                   | —             |          10   | —                           | 226.9          | 1.255           | 36.1   |
| NL     | Netherlands          |          2025 | Blended |          5.81 | 5.06           | 0.23                | 87.1          |          34.2 | 57.3                        | 380.8          | 0.439           | 25.7   |
| NO     | Norway               |          2025 | Blended |          5.54 | 4.55           | 0.75                | 82.2          |           0   | 82.2                        | 1085.6         | 1.043           | 26.5   |
| KR     | Korea, Rep.          |          2025 | Pure    |          5.38 | —              | 2.18                | —             |          33   | —                           | 181.5          | 0.286           | 32.9   |
| TW     | Taiwan, China        |          2025 | Pure    |          5.29 | —              | 1.18                | —             |          20   | —                           | —              | —               | —      |
| TH     | Thailand             |          2025 | Pure    |          5.09 | —              | —                   | —             |           0.5 | —                           | 231.6          | 0.882           | 33.3   |
| JP     | Japan                |          2024 | Pure    |          5.02 | 2.33           | 1.82                | 46.4          |           0   | 46.4                        | 62.7           | 0.113           | 32.3   |
| BR     | Brazil               |          2024 | Pure    |          4.81 | 2.03           | 1.86                | 42.1          |          30   | 29.5                        | 49.4           | 0.211           | 50.3   |
| CA     | Canada               |          2026 | Blended |          4.19 | 2.4            | 0.9                 | 57.3          |           0   | 57.3                        | 120.6          | 0.181           | 31.5   |
| PT     | Portugal             |          2024 | Pure    |          3.4  | 2.24           | —                   | 66.0          |          20   | 52.8                        | 494.0          | 0.975           | 33.9   |
| HU     | Hungary              |          2024 | Blended |          3.38 | 2.54           | —                   | 75.2          |           0   | 75.2                        | 683.3          | 1.371           | 30.6   |
| IL     | Israel               |          2024 | Pure    |          2.85 | 1.81           | —                   | 63.6          |          35   | 41.3                        | 278.5          | 0.462           | 38.3   |
| MY     | Malaysia             |          2025 | Pure    |          1.93 | —              | —                   | —             |           0   | —                           | 169.1          | 0.407           | 40.7   |
| BE     | Belgium              |          2024 | Pure    |          1.66 | 1.14           | —                   | 68.9          |           0   | 68.9                        | 171.1          | 0.229           | 26.8   |
| IN     | India                |          2024 | Pure    |          1.42 | —              | —                   | —             |          30   | —                           | 4.3            | 0.036           | 23.0   |
| TR     | Turkiye              |          2020 | Pure    |          1.33 | —              | —                   | —             |          20   | —                           | 37.7           | 0.083           | 43.7   |
| HK     | Hong Kong SAR, China |          2026 | Pure    |          1.2  | 0.65           | 0.48                | 54.0          |           0   | 54.0                        | 226.6          | 0.281           | —      |
| PH     | Philippines          |          2025 | Pure    |          1.13 | —              | —                   | —             |          20   | —                           | 29.2           | 0.232           | 39.3   |
| IE     | Ireland              |          2025 | Pure    |          0.98 | 0.57           | 0.27                | 57.9          |           0   | 57.9                        | 212.0          | 0.145           | 29.0   |
| MX     | Mexico               |          2023 | Pure    |          0.96 | 0.56           | —                   | 58.2          |           7   | 54.1                        | 13.5           | 0.052           | 42.6   |
| NZ     | New Zealand          |          2025 | Pure    |          0.95 | 0.51           | 0.23                | 53.9          |           0   | 53.9                        | 205.8          | 0.359           | —      |

### Top 25 Markets by Annual Gross Sales Per Capita (PPP USD)

| iso2   | country_name_en      |   fiscal_year | scope   |   sales_pc_ppp |   sales_pc_usd |   sales_pct_gdp | obs_rtp_pct   | tax_regime_type       |   top_tax_pct |
|:-------|:---------------------|--------------:|:--------|---------------:|---------------:|----------------:|:--------------|:----------------------|--------------:|
| SG     | Singapore            |          2025 | Blended |         2628.6 |         1590.1 |           1.609 | 74.4          | tax_free              |           0   |
| NO     | Norway               |          2025 | Blended |         1085.6 |          987   |           1.043 | 82.2          | tax_free              |           0   |
| PL     | Poland               |          2024 | Blended |          908.5 |          475.8 |           1.664 | 91.5          | threshold_withholding |          10   |
| HU     | Hungary              |          2024 | Blended |          683.3 |          355.2 |           1.371 | 75.2          | tax_free              |           0   |
| TT     | Trinidad and Tobago  |          2023 | Pure    |          636.5 |          323.2 |           1.705 | —             | tax_free              |           0   |
| IT     | Italy                |          2024 | Pure    |          603.9 |          416.5 |           0.959 | 71.4          | threshold_withholding |          20   |
| PT     | Portugal             |          2024 | Pure    |          494   |          298.2 |           0.975 | 66.0          | threshold_withholding |          20   |
| ES     | Spain                |          2025 | Pure    |          479.5 |          309.4 |           0.8   | 62.4          | threshold_withholding |          20   |
| FR     | France               |          2024 | Pure    |          465.1 |          356.1 |           0.727 | 68.7          | tax_free              |           0   |
| PA     | Panama               |          2024 | Pure    |          406.8 |          183.8 |           0.926 | 44.0          | tax_free              |           0   |
| NL     | Netherlands          |          2025 | Blended |          380.8 |          321.3 |           0.439 | 87.1          | threshold_withholding |          34.2 |
| PR     | Puerto Rico (US)     |          2024 | Pure    |          311.2 |          242.2 |           0.596 | —             | progressive_income    |          20   |
| US     | United States        |          2024 | Blended |          306.3 |          306.3 |           0.34  | 67.0          | progressive_income    |          37   |
| UY     | Uruguay              |          2024 | Pure    |          281.9 |          185.5 |           0.736 | —             | flat_withholding      |          12   |
| IL     | Israel               |          2024 | Pure    |          278.5 |          281.4 |           0.462 | 63.6          | threshold_withholding |          35   |
| TH     | Thailand             |          2025 | Pure    |          231.6 |           71.1 |           0.882 | —             | flat_withholding      |           0.5 |
| VN     | Viet Nam             |          2025 | Pure    |          226.9 |           63.6 |           1.255 | —             | threshold_withholding |          10   |
| HK     | Hong Kong SAR, China |          2026 | Pure    |          226.6 |          160.3 |           0.281 | 54.0          | tax_free              |           0   |
| IE     | Ireland              |          2025 | Pure    |          212   |          179.9 |           0.145 | 57.9          | tax_free              |           0   |
| NZ     | New Zealand          |          2025 | Pure    |          205.8 |          178   |           0.359 | 53.9          | tax_free              |           0   |
| JM     | Jamaica              |          2024 | Blended |          197.9 |          119   |           1.487 | —             | tax_free              |           0   |
| KR     | Korea, Rep.          |          2025 | Pure    |          181.5 |          104.2 |           0.286 | —             | progressive_income    |          33   |
| CR     | Costa Rica           |          2024 | Pure    |          177.1 |          104.6 |           0.524 | —             | tax_free              |           0   |
| BE     | Belgium              |          2024 | Pure    |          171.1 |          139.2 |           0.229 | 68.9          | tax_free              |           0   |
| MY     | Malaysia             |          2025 | Pure    |          169.1 |           53.5 |           0.407 | —             | tax_free              |           0   |

---

## 4. Global Geography of Legal Status, Taxation, History & Mechanics (223 Sovereign States & Territories)

### Global Legal Status

| has_national_lottery   |   n_countries |
|:-----------------------|--------------:|
| yes                    |           151 |
| prohibited             |            40 |
| regional_supranational |            16 |
| subnational_only       |             9 |
| historical_only        |             7 |

### Global Taxation Regimes on Winnings

| tax_regime_type       |   n_countries |
|:----------------------|--------------:|
| tax_free              |            82 |
| flat_withholding      |            46 |
| threshold_withholding |            41 |
| not_applicable        |            41 |
| progressive_income    |             9 |
| mixed                 |             4 |

### Game Mechanic Families Across World Regions (583 Games)

| region   |   annuity_matrix |   digits_draw |   hybrid |   keno_style |   matrix_draw |   matrix_plus_bonus |   passive_raffle_ticket |   prize_linked_savings_benchmark |   regional_wheels |
|:---------|-----------------:|--------------:|---------:|-------------:|--------------:|--------------------:|------------------------:|---------------------------------:|------------------:|
| Africa   |                0 |             0 |        0 |            0 |            31 |                   6 |                       1 |                                0 |                 0 |
| Americas |                8 |           117 |        2 |            9 |           138 |                  45 |                      22 |                                0 |                 0 |
| Asia     |                1 |            21 |        1 |            4 |            27 |                  20 |                       5 |                                0 |                 0 |
| Europe   |                3 |            11 |        3 |           13 |            34 |                  36 |                       5 |                                1 |                 1 |
| Global   |                1 |             0 |        0 |            0 |             0 |                   3 |                       0 |                                0 |                 0 |
| Oceania  |                1 |             3 |        0 |            1 |             3 |                   5 |                       1 |                                0 |                 0 |

### Oldest Documented National Lottery Traditions

| iso2   | country_name_en    |   first_recorded_lottery_year | modern_national_lottery_year   | notable_annual_event                                                  |
|:-------|:-------------------|------------------------------:|:-------------------------------|:----------------------------------------------------------------------|
| CN     | China              |                          -200 | 1987                           | Union Lotto (Shuangseqiu) & Super Lotto (Daletou)                     |
| BE     | Belgium            |                          1441 | 1934                           | Lotto & EuroMillions Extra Draws                                      |
| NL     | Netherlands        |                          1445 | 1726                           | Oudejaarstrekking (Staatsloterij New Year's Eve Draw, Dec 31)         |
| IT     | Italy              |                          1530 | 1863                           | Lotteria Italia (Epiphany Draw, Jan 6) & SuperEnalotto                |
| FR     | France             |                          1539 | 1933                           | Super Loto du Patrimoine & Vendredi 13 Super Loto                     |
| GB     | United Kingdom     |                          1569 | 1994                           | National Lottery Saturday Lotto & EuroMillions UK Millionaire Maker   |
| US     | United States      |                          1612 | 1964                           | Powerball & Mega Millions Billion-Dollar Jackpot Runs                 |
| DE     | Germany            |                          1614 | 1955                           | Lotto 6aus49 Saturday Draw & Silvester-Millionen                      |
| JP     | Japan              |                          1624 | 1945                           | Nenmatsu Jumbo Takarakuji (Year-End Jumbo, Dec 31)                    |
| RU     | Russian Federation |                          1700 | 1970                           | Russkoye Loto Novogodniy Milliard (New Year's Billion, Jan 1)         |
| VA     | Holy See           |                          1731 | —                              | Papal Charity Raffle (occasional)                                     |
| AT     | Austria            |                          1751 | 1986                           | Lotto 6 aus 45 & Österreichische Klassenlotterie                      |
| DK     | Denmark            |                          1753 | 1948                           | Lotto, Vikinglotto & Klasselotteriet                                  |
| CZ     | Czechia            |                          1754 | 1956                           | Sportka & Eurojackpot                                                 |
| HU     | Hungary            |                          1762 | 1957                           | Ötöslottó 5/90                                                        |
| ES     | Spain              |                          1763 | 1812                           | Sorteo Extraordinario de Navidad (El Gordo, Dec 22) & El Niño (Jan 6) |
| PL     | Poland             |                          1768 | 1955                           | Lotto 6/49 & Eurojackpot                                              |
| MX     | Mexico             |                          1770 | 1770                           | Sorteo Gordo de Navidad (Dec 24) & Sorteo Magno (Dec 31)              |
| SE     | Sweden             |                          1771 | 1997                           | Triss & Lotto / Eurojackpot                                           |
| IE     | Ireland            |                          1780 | 1987                           | Christmas Millionaire Raffle                                          |

### Hardest Active Matrix Jackpot Odds Worldwide (Excl. Keno & Hybrids)

| game_id            | iso2   | game_name                                          | mechanic_family   | main_matrix   |   jackpot_odds_denominator | nominal_rtp_pct   | record_jackpot_usd   |
|:-------------------|:-------|:---------------------------------------------------|:------------------|:--------------|---------------------------:|:------------------|:---------------------|
| it_superenalotto   | IT     | SuperEnalotto                                      | matrix_plus_bonus | 6/90          |                  622614630 | 60.0              | 397000000.0          |
| tr_sayisal_loto    | TR     | Turkey Çılgın Sayısal Loto (formerly Sayısal Loto) | matrix_plus_bonus | 6/90          |                  622614630 | 55.0              | 28142648.0           |
| zm_6_of_90_daily   | ZM     | Zambia 6/90 Daily Lotto                            | matrix_draw       | 6/90          |                  622614630 | —                 | —                    |
| zm_africa_millions | ZM     | Zambia Africa Millions (6/90+1)                    | matrix_draw       | 6/90          |                  622614630 | —                 | —                    |
| us_powerball       | US     | Powerball                                          | matrix_plus_bonus | 5/69          |                  292201338 | 50.0              | 2040000000.0         |
| us_mega_millions   | US     | Mega Millions                                      | matrix_plus_bonus | 5/70          |                  290472336 | 50.0              | 1602000000.0         |
| br_mais_milionaria | BR     | +Milionaria                                        | matrix_plus_bonus | 6/50          |                  238360500 | 43.35             | 44500000.0           |
| de_lotto_6aus49    | DE     | German Lotto 6aus49                                | matrix_plus_bonus | 6/49          |                  139838160 | 50.0              | 52500000.0           |
| es_la_primitiva    | ES     | La Primitiva                                       | matrix_plus_bonus | 6/49          |                  139838160 | 55.0              | 115000000.0          |
| eu_eurojackpot     | INTL   | Eurojackpot                                        | matrix_plus_bonus | 5/50          |                  139838160 | 50.0              | 130000000.0          |
| eu_euromillions    | INTL   | EuroMillions                                       | matrix_plus_bonus | 5/50          |                  139838160 | 50.0              | 270000000.0          |
| au_powerball       | AU     | Powerball Australia                                | matrix_plus_bonus | 7/35          |                  134490400 | 60.0              | 131578947.37         |
| ca_lotto_max       | CA     | Lotto Max                                          | matrix_plus_bonus | 7/52          |                  133784560 | 48.0              | 64285714.29          |
| ca_quebec_max      | CA     | Québec Max                                         | matrix_plus_bonus | 7/52          |                  133784560 | 50.0              | 1428571.43           |
| ca_western_max     | CA     | Western Max                                        | matrix_plus_bonus | 7/50          |                   99884400 | 50.0              | 1428571.43           |
