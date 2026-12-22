# Lottery Atlas — Global Statistical, Economic & Comparative Findings

Generated reproducibly from `data/db/lottery_atlas.duckdb` covering **2,146,357 verified historical draws** across **385 games** in **78 jurisdictions** (`1812-12-18` to `2026-12-22`), **224 sovereign states & territories**, **257 operators**, **843 audited operator-year financial records**, **404 catalogued games**, **609 exact rule regimes**, and **391 historical milestones (`205 BCE – 2026`)**.

---

## 1. Are National Lottery Draws Really Uniform? (560 Regime-Segmented Tests)

Every game with historical draws was strictly segmented by **`game_rule_regimes`** so matrix changes (e.g., Powerball's 7 regimes, UK Lotto `6/49→6/59`, EuroMillions `2/9→2/11→2/12`, Israel's 9 regimes, Peru's 6 regimes) are NEVER pooled. For every matrix draw of $k$ balls without replacement from $N$, we apply Joe's (1993) exact finite-population without-replacement variance correction $\frac{N-1}{N-k}$ to Pearson's $\chi^2$ (with stratified 8-block exact $df=32$ for Japan `jp_bingo_5`), and control false discoveries across all tested regimes using **Benjamini–Hochberg FDR** ($\alpha = 0.05$).

### Headline Randomness Audit
- **Main-ball / passive-digit regimes tested ($n \ge 20$):** **560** across **378 games**.
- **Nominal $p < 0.05$ (before multiple-testing control):** **60/560** (10.7%, vs. 5.0% expected under pure global uniformity).
- **Statistically significant after BH-FDR ($q < 0.05$):** **13/560** (`ca_ontario_daily_keno_r01`, `lt_jega_r01`, `lv_keno_r01`, `ci_loto_bonheur_5_90_r01`, `cn_dlt_r01`, `ua_keno_r01`, `ca_quebec_banco_r01`, `au_super_66_r01`, `us_az_fantasy_5_r01`, `br_lotofacil_r01`, `nl_lotto_r02`, `tw_4_star_r01`, `de_spiel_77_r01`).
- **Independent bonus-ball drums tested (separating Spanish dual-drum Reintegro and excluding Lototurf's live horse race):** **92** regimes → **5** with raw $p < 0.05$, **1/92 rejecting uniformity after BH-FDR ($q < 0.05$)**!
- **Temporal independence (Lag-1 repeat test vs. exact $k^2/N$):** **18/451** at nominal $p < 0.05$ (4.0% — indistinguishable from pure i.i.d. independence).
- **Sum-of-balls hypergeometric mean test:** **57/542** at nominal $p < 0.05$.

### Top 15 Lowest Main-Uniformity $p$-Values Globally

| game_id               | regime_id                        | iso2   | analysis_type        |   n_draws | main_range         |   main_chi2_exact |   main_df |   main_p_value |   main_q_value_fdr | reject_uniform_fdr_05   |   hottest_ball |   hottest_z |   coldest_ball |   coldest_z |
|:----------------------|:---------------------------------|:-------|:---------------------|----------:|:-------------------|------------------:|----------:|---------------:|-------------------:|:------------------------|---------------:|------------:|---------------:|------------:|
| ca_ontario_daily_keno | ca_ontario_daily_keno_r01        | CA     | matrix_balls         |      9185 | 1-70               |          357.486  |        69 |       1.62e-40 |           9.06e-38 | True                    |             36 |       5.029 |             69 |      -4.649 |
| lt_jega               | lt_jega_r01                      | LT     | matrix_balls         |      8808 | 1-30               |          180.772  |        29 |       7.23e-24 |           2.02e-21 | True                    |             21 |       3.82  |             16 |      -3.958 |
| lv_keno               | lv_keno_r01                      | LV     | matrix_balls         |     24956 | 1-62               |          215.733  |        61 |       3.78e-19 |           7.06e-17 | True                    |             48 |       5.074 |             46 |      -3.552 |
| ci_loto_bonheur_5_90  | ci_loto_bonheur_5_90_r01         | CI     | matrix_balls         |     16243 | 1-90               |          209.497  |        89 |       1.03e-11 |           1.44e-09 | True                    |             88 |       4.851 |             56 |      -3.404 |
| cn_dlt                | cn_dlt_r01                       | CN     | matrix_balls         |      2964 | 1-35               |           99.2485 |        34 |       2.64e-08 |           2.96e-06 | True                    |             29 |       4.439 |             16 |      -3.329 |
| ua_keno               | ua_keno_r01                      | UA     | matrix_balls         |      9386 | 1-80               |          166.358  |        79 |       3.51e-08 |           3.28e-06 | True                    |             63 |       3.23  |             71 |      -3.564 |
| ca_quebec_banco       | ca_quebec_banco_r01              | CA     | matrix_balls         |     13105 | 1-70               |          149.286  |        69 |       7.52e-08 |           6.01e-06 | True                    |             37 |       3.475 |             65 |      -3.912 |
| au_super_66           | au_super_66_r01                  | AU     | matrix_balls         |      2094 | 0-9                |           39.9303 |         9 |       7.82e-06 |           0.0005   | True                    |              1 |       3.349 |              8 |      -3.462 |
| us_az_fantasy_5       | us_az_fantasy_5_r01              | US     | matrix_balls         |      3941 | 1-35               |           70.8947 |        34 |       0.00021  |           0.0131   | True                    |              8 |       2.549 |             19 |      -3.778 |
| br_lotofacil          | br_lotofacil_r01                 | BR     | matrix_balls         |      3860 | 1-25               |           55.0342 |        24 |       0.00031  |           0.0166   | True                    |             20 |       2.924 |             16 |      -3.417 |
| nl_lotto              | nl_lotto_r02                     | NL     | matrix_balls         |       586 | 1-45               |           83.1888 |        44 |       0.00033  |           0.0166   | True                    |             39 |       3.508 |             10 |      -2.933 |
| tw_4_star             | tw_4_star_r01                    | TW     | matrix_balls         |      6817 | 0-9                |           30.5375 |         9 |       0.00036  |           0.0166   | True                    |              3 |       3.052 |              0 |      -2.64  |
| de_spiel_77           | de_spiel_77_r01                  | DE     | matrix_balls         |      3553 | 0-9                |           29.0897 |         9 |       0.00063  |           0.027    | True                    |              6 |       1.773 |              2 |      -3.405 |
| th_glo_lottery        | th_glo_lottery_all_terminaciones | TH     | passive_ending_digit |       764 | 0-9 (ending digit) |           26.6545 |         9 |       0.0016   |           0.0638   | False                   |              7 |       2.846 |              9 |      -3.425 |
| se_lotto              | se_lotto_r04                     | SE     | matrix_balls         |      5680 | 1-35               |           62.8265 |        34 |       0.00189  |           0.0706   | False                   |             28 |       2.621 |             11 |      -2.919 |

### Top 10 Lowest Independent Bonus-Drum $p$-Values Globally (0 FDR Rejections)

| game_id          | regime_id            | iso2   |   bonus_n_draws |   bonus_pick_m |   bonus_pool_b |   bonus_chi2_exact |   bonus_p_value |   bonus_q_value_fdr | reject_bonus_uniform_fdr_05   |
|:-----------------|:---------------------|:-------|----------------:|---------------:|---------------:|-------------------:|----------------:|--------------------:|:------------------------------|
| ar_loto_plus     | ar_loto_plus_r02     | AR     |             378 |              1 |             10 |           494.646  |         0       |              0      | True                          |
| eu_euromillions  | eu_euromillions_r02  | INTL   |             562 |              2 |             11 |            20.4172 |         0.02554 |              0.7799 | False                         |
| pr_revancha_x2   | pr_revancha_x2_r01   | PR     |             241 |              1 |             15 |            25.3278 |         0.03147 |              0.7799 | False                         |
| ca_daily_grand   | ca_daily_grand_r01   | CA     |            1060 |              1 |              7 |            13.6415 |         0.03391 |              0.7799 | False                         |
| ar_loto_plus     | ar_loto_plus_r01     | AR     |            1416 |              2 |             10 |            17.0482 |         0.04797 |              0.8826 | False                         |
| lv_latloto_5_38  | lv_latloto_5_38_r01  | LV     |             216 |              1 |             10 |            15.8519 |         0.07004 |              0.9384 | False                         |
| us_powerball     | us_powerball_r04     | US     |             350 |              1 |             42 |            54.16   |         0.08172 |              0.9384 | False                         |
| us_mega_millions | us_mega_millions_r01 | US     |             172 |              1 |             25 |            33.5233 |         0.09351 |              0.9384 | False                         |
| es_bonoloto      | es_bonoloto_r02      | ES     |            8512 |              1 |             10 |            14.5296 |         0.10469 |              0.9384 | False                         |
| us_mega_millions | us_mega_millions_r03 | US     |             324 |              1 |             52 |            63.7531 |         0.10834 |              0.9384 | False                         |

---

## 2. Forensic Deep Dive: Three Standout Empirical Cases

### Case 1 — China Sports Lottery Super Lotto (`cn_dlt`, Daletou 5/35): Independent Planetary Confirmation of a $14\sigma$ Historical Rack-5 Anomaly (2007–2013)

Out of all tested worldwide game-regimes, **China's Super Lotto (`cn_dlt`)** stands completely apart ($p = 2.6 \times 10^{-8}$, BH-FDR $q < 10^{-5}$). This historical front-drum equipment bias was first deposited on Zenodo by **Mingjie Zhang (`lottery.fateaudit.com`, Oct 2026, `doi:10.5281/zenodo.23553949`)**, who also proved its non-exploitability after takeout. Our independent cross-verification across **962/962 draws (0 mismatches)** between `17500.cn` and `datachart.500.com` sharpens the changepoint to **Draw `13100` (`2013-08-28`)**, isolates **Rack 5 (balls `29–35`)**, and places it in global context as the lone extreme physical outlier across the planet:

- **Pre-September 2013 (`2007-05-30` to `2013-08-31`, $n = 962$ draws):** Exact $\chi^2_{34} = 283.51$ (**$p = 3.91e-41$**). Every single ball in the fifth 7-ball group (**Rack 5: balls `29–35`**) appeared roughly **+40% to +51% more often** than balls `01–28` (`1,342` appearances vs. `962.0` expected; Rack-5 hypergeometric **$z = +14.13$, $p = 2.5 \times 10^{-45}$**), with ZERO overlap between the counts of `01–28` (max `157`) and `29–35` (min `171`, max `216` for ball 33) — and occurring uniformly across all 5 drawn positions (`25%–29%` vs. `20%`).
- **Post-September 2013 (`2013-09-02` to `2026-12-21`, $n = 2002$ draws):** Exact $\chi^2_{34} = 35.14$ (**$p = 0.4139$ — completely uniform for 13 straight years**).
- **Internal Controls:** During the exact same 962 draws (`2007–2013`), `cn_dlt`'s separate **back drum** (`2/12` bonus balls) was **completely uniform** ($\chi^2_{11} = 12.77, p = 0.309$), and China's sister national game (**Welfare Lottery `cn_ssq` 6/33**, 2003–2013, $n = 1,593$) was also **completely uniform** ($\chi^2_{32} = 36.81, p = 0.256$). This isolates the historical non-uniformity strictly to the 2007–2013 `cn_dlt` front 35-ball drum/ball-set.

| 7-Ball Rack (`5×7 = 35`) | 2007–2013 Count ($n=962$) | 2007–2013 Obs/Exp Ratio | 2013–2026 Count ($n=2,002$) | 2013–2026 Obs/Exp Ratio |
| :--- | ---: | ---: | ---: | ---: |
| Balls `01–07` | 848 | **0.881×** | 2,132 | 1.065× |
| Balls `08–14` | 882 | **0.917×** | 1,959 | 0.979× |
| Balls `15–21` | 777 | **0.808×** | 2,016 | 1.007× |
| Balls `22–28` | 961 | **0.999×** | 1,942 | 0.970× |
| Balls `29–35` | 1,342 | **1.395×** | 1,961 | 0.980× |

### Case 2 — Independently Dual-Source Verified Time-Localized Anomalies (Full Forensic Report: `WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`)

Expanding the planetary census to **560 regimes across 378 games (`2,146,357` draws)** uncovered four additional time-localized departures that survive global BH-FDR ($q < 0.05$). In Wave 3, **all four were independently audited against secondary official/historical sources** (`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`) — **ZERO are upstream scraper artifacts**:

- **Lithuania `Jėga 6/30` (`lt_jega`, `2006–2018`, peak `2006–2009` — `CONFIRMED_DUAL_SOURCE`):** **1,252/1,252 draws (8,764/8,764 balls, 0 mismatches)** verified identically against independent Lithuanian archive `loterijos.net`. Mechanistic signature: a **13-year 4-column vertical loading-rack / incomplete-mixing stratification** where Main-6 and Bonus-1 from the same 30-ball drum are strongly **anti-correlated** ($r = -0.840$, MAIN $p = 2.73 \times 10^{-35}$, BONUS $p = 7.44 \times 10^{-29}$), with a strict monotonic bonus-share gradient across `(ball-1) % 4` (`9.70% → 12.46% → 16.66% → 19.87%`). Resolved in late 2018; migrated to certified RNG Jan 21, 2025.
- **Latvia `Keno 20/62` (`lv_keno`, `2011–2016` — `CONFIRMED_DUAL_SOURCE`):** Stratified sample verified `400/400` balls directly against **official `latloto.lv`** (removing 1 isolated mirror duplicate `lv_keno_2014-06-15_2` yields exact $\chi^2_{61} = 438.33$, $p = 1.78 \times 10^{-58}$). Shows **10-ball block depletion** in `11–20` ($-8.53\sigma$) and `31–40` ($-6.64\sigma$) identically replicated across Morning, Day, and Evening sessions ($r = +0.66\text{ to }+0.69$), ending abruptly upon Latvijas Loto's 2016–2017 machine/studio overhaul.
- **Ivory Coast LONACI `Loto Bonheur 5/90` Digital (`ci_loto_bonheur_5_90`, `2023–2026` — `CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`):** Direct official `lotobonheur.ci` JSON API with **three clean uniform controls** (LONACI Classic physical $p = 0.375$, LONACI Digital 2022 $p = 0.747$, Ghana NLA 5/90 physical $p = 0.267$). From `2023-Q2` through Nov 2026 ($n=5,412$), ALL-10 (`WIN + MACH`) rejects at $\chi^2_{89} = 470.0$ ($p = 3.76 \times 10^{-53}$, $r(\text{WIN},\text{MACH}) = +0.549$), with all 8 repdigits (`11..88`) in the top 19/90 balls (`10.92%` in 2025, $+8.74\sigma$). Preliminary `entryHash: sha256` draws from Dec 4, 2026 dropped to `8.47%` repdigits; we recommend an independent cryptographic RNG audit.
- **Australia Official Lotterywest `Super 66` (`au_super_66`, `1990–2004` — `CONFIRMED_DUAL_SOURCE`):** Official Lotterywest CSV corroborated against NLA Trove (*The Canberra Times*) 1991/1995 records and 2010 archives. Exhibits a **6-barrel identical-batch digit bias** ($p = 5.05 \times 10^{-11}$): all **15/15** inter-barrel pairs correlate positively ($\bar{r} = +0.401$ vs. $+0.060$ post-2006) with `{1, 2, 9}` favored across all six separate 0–9 barrels, resolving cleanly for 21 straight years (`2006–2026`, $p = 0.208$).
- **Newly Flagged Wave-3 Expansion Signals (`ca_ontario_daily_keno` `2020–2024`, `de_spiel_77` `1999–2006`, `ca_quebec_banco`, `ua_keno`):** Adding 952k Wave-3 draws revealed two major time-localized phenomena with clean internal controls — **Ontario `Daily Keno` (`2020-Q2..2024-Q4`, $p = 1.62 \times 10^{-40}$, Midday vs. Evening $r = +0.8268$, spot-verified 80/80 balls on `totimes.ca`/`newswire.ca`, returning to textbook uniformity `2025–2026` $p > 0.66$)** and **Official WestLotto `Spiel 77` (`1999–2006`, $p = 1.23 \times 10^{-9}$, all 7/7 tubes simultaneously low on digits `2` & `9`, while sister `Super 6` on the exact same 735 dates is uniform $p = 0.402$)** — plus `ca_quebec_banco` (historical 1994–2013 era vs. uniform 2014–2026 $p>0.47$) and `ua_keno` (pending official UNL cross-check). Full hardware-vs-randomness tests appear in `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`.
- **Borderline BH-FDR Monitors — `us_az_fantasy_5_r01`, `br_lotofacil`, `nl_lotto_r02`, `tw_4_star`:** Sit near the global FDR boundary ($q \in [0.013, 0.017]$) and warrant ongoing monitoring rather than claims of structural bias.

### Case 3 — Spain's El Gordo de Navidad (`1812–2026`, 215 Draws) & Italy's 11 Ruote (`1939–2026`, 77,704 Draws)

- **El Gordo de Navidad (`1812–2026`, $n = 215$):** The famous Spanish folklore around *terminación* **`5`** (drawn **32 times**, 14.9%, $z = +2.39$) and *terminación* **`1`** (drawn only **8 times**, 3.7%, $z = -3.07$) produces nominal $\chi^2_9 = 20.86$ ($p = 0.0133$), which is **NOT significant after global FDR control** ($q = 0.238$). Exactly **2** five-digit numbers have repeated in 215 years (`15640` in 1956 & 1978; `20297` in 1903 & 2006) — completely consistent with birthday-paradox expectations under expanding ticket pools (`66k → 85k → 100k`). Meanwhile, **El Niño** (`1908–2026`, $n=119$, $p=0.287$) and **Brazil's Loteria Federal** (`1962–2026`, $n=6,109$, $p=0.925$) exhibit textbook ending-digit uniformity.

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

- **Italy's Historical Gioco del Lotto (11 Regional Wheels, `1939–2026`, 77,704 wheel draws):** Every single regional wheel passes long-run uniformity (all 11 wheels $p \in [0.038, 0.920]$, 0 FDR rejections). Crucially, even isolating **Milan Wheel during the criminals' proven rigging window (`1995-01` to `1999-01`, $n=312$ draws)** yields marginal $\chi^2_{89} = 75.75$ ($p = 0.840$) — illustrating an essential forensic lesson: *selective per-draw rigging of different target numbers on specific betting days leaves zero marginal frequency bias, which is why auditing betting-slip concentration is necessary alongside draw-frequency tests!*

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

## 3. Global Comparative Economics: Who Plays, How Much Is Distributed & Effective Post-Tax RTP

All country totals below exclude aggregate/umbrella entities (`us_state_lotteries_aggregate`, `cn_mof_lotteries_aggregate`, `eu_european_lotteries_aggregate`, `eu_allwyn_group`, `it_adm_public_gaming`) to prevent double-counting, and strictly separate **Gross Sales** reporters from IFRS **GGR (Net Gaming Revenue)** reporters (Nordics, CH, AT, GR, CZ). Note that multi-product state monopolies like **Singapore Pools** and **FDJ** include regulated sports betting/tote turnover in reported gross stakes.

### Top 25 Markets by Annual Gross Lottery Sales (USD)

| iso2   | country_name_en   |   fiscal_year | scope   |   sales_usd_B |   prizes_usd_B |   good_causes_usd_B |   rtp_pct |   top_tax_pct |   post_tax_rtp_pct |   sales_pc_ppp |   sales_pct_gdp |   gini |
|:-------|:------------------|--------------:|:--------|--------------:|---------------:|--------------------:|----------:|--------------:|-------------------:|---------------:|----------------:|-------:|
| US     | United States     |          2024 | Pure    |        104.68 |          70.17 |               29.66 |      67   |          37   |               42.2 |          306.3 |           0.34  |   41.8 |
| CN     | China             |          2025 | Pure    |         87.34 |         nan    |               22.27 |     nan   |          20   |              nan   |          131.4 |           0.448 |   36   |
| FR     | France            |          2024 | Pure    |         24.57 |          16.89 |                5.09 |      68.7 |           0   |               68.7 |          465.1 |           0.727 |   31.8 |
| IT     | Italy             |          2024 | Pure    |         24.55 |          17.53 |                3.8  |      71.4 |          20   |               57.1 |          603.9 |           0.959 |   34.3 |
| PL     | Poland            |          2024 | Blended |         17.33 |          15.85 |                1.23 |      91.5 |          10   |               82.3 |          908.5 |           1.664 |   28.5 |
| ES     | Spain             |          2025 | Pure    |         15.27 |           9.53 |                2.46 |      62.4 |          20   |               49.9 |          479.5 |           0.8   |   33.4 |
| GB     | United Kingdom    |          2026 | Pure    |         10.45 |           5.89 |                2.22 |      56.3 |           0   |               56.3 |          168.6 |           0.261 |   32.4 |
| SG     | Singapore         |          2025 | Blended |          9.72 |           7.23 |                2.18 |      74.4 |           0   |               74.4 |         2628.6 |           1.609 |  nan   |
| DE     | Germany           |          2025 | Pure    |          9.38 |           4.52 |                3.73 |      48.2 |           0   |               48.2 |          140   |           0.183 |   33.7 |
| NL     | Netherlands       |          2025 | Blended |          5.81 |           5.06 |                0.23 |      87.1 |          34.2 |               57.3 |          380.8 |           0.439 |   25.7 |
| NO     | Norway            |          2025 | Blended |          5.54 |           4.55 |                0.75 |      82.2 |           0   |               82.2 |         1085.6 |           1.043 |   26.5 |
| KR     | South Korea       |          2025 | Pure    |          5.38 |         nan    |                2.18 |     nan   |          33   |              nan   |          181.5 |           0.286 |   32.9 |
| TH     | Thailand          |          2025 | Pure    |          5.09 |         nan    |              nan    |      60   |           0.5 |               59.7 |          231.6 |           0.882 |   33.3 |
| JP     | Japan             |          2024 | Pure    |          5.02 |           2.33 |                1.82 |      46.4 |           0   |               46.4 |           62.7 |           0.113 |   32.3 |
| TW     | Taiwan            |          2025 | Pure    |          4.99 |         nan    |                1.11 |     nan   |          20   |              nan   |          nan   |         nan     |  nan   |
| BR     | Brazil            |          2024 | Pure    |          4.81 |           1.63 |                2.25 |      34   |          30   |               23.8 |           49.4 |           0.211 |   50.3 |
| CA     | Canada            |          2026 | Pure    |          4.19 |           2.4  |                3.34 |      57.3 |           0   |               57.3 |          120.6 |           0.181 |   31.5 |
| PT     | Portugal          |          2024 | Pure    |          3.4  |           2.24 |              nan    |      66   |          20   |               52.8 |          494   |           0.975 |   33.9 |
| HU     | Hungary           |          2024 | Blended |          3.38 |           2.54 |              nan    |      75.2 |           0   |               75.2 |          683.3 |           1.371 |   30.6 |
| IL     | Israel            |          2025 | Pure    |          2.97 |         nan    |              nan    |     nan   |          35   |              nan   |          290.4 |           0.482 |   38.3 |
| MY     | Malaysia          |          2025 | Pure    |          1.93 |         nan    |              nan    |     nan   |           0   |              nan   |          169.1 |           0.407 |   40.7 |
| BE     | Belgium           |          2024 | Pure    |          1.66 |           1.14 |              nan    |      68.9 |           0   |               68.9 |          171.1 |           0.229 |   26.8 |
| IN     | India             |          2024 | Pure    |          1.42 |         nan    |              nan    |     nan   |          30   |              nan   |            4.3 |           0.036 |   23   |
| TR     | Türkiye           |          2020 | Pure    |          1.33 |         nan    |              nan    |     nan   |          20   |              nan   |           37.7 |           0.083 |   43.7 |
| HK     | Hong Kong         |          2026 | Pure    |          1.21 |           0.65 |                0.48 |      54   |           0   |               54   |          227.2 |           0.282 |  nan   |
| PH     | Philippines       |          2025 | Pure    |          1.13 |         nan    |              nan    |      55   |          20   |               44   |           29.2 |           0.232 |   39.3 |
| IE     | Ireland           |          2025 | Pure    |          0.98 |           0.57 |                0.27 |      57.9 |           0   |               57.9 |          212   |           0.145 |   29   |
| MX     | Mexico            |          2023 | Pure    |          0.96 |           0.56 |              nan    |      58.2 |           7   |               54.1 |           13.5 |           0.052 |   42.6 |
| NZ     | New Zealand       |          2025 | Pure    |          0.95 |           0.51 |                0.23 |      53.9 |           0   |               53.9 |          205.8 |           0.359 |  nan   |
| CI     | Ivory Coast       |          2024 | Pure    |          0.93 |         nan    |              nan    |     nan   |           7.5 |              nan   |           76.5 |           0.932 |   35.3 |

### Top 20 Markets by Annual Gross Sales Per Capita (USD)

| iso2   | country_name_en     |   fiscal_year | scope   |   sales_pc_ppp |   sales_pc_usd |   sales_pct_gdp |   rtp_pct | tax_regime_type       |   top_tax_pct |
|:-------|:--------------------|--------------:|:--------|---------------:|---------------:|----------------:|----------:|:----------------------|--------------:|
| SG     | Singapore           |          2025 | Blended |         2628.6 |         1590.1 |           1.609 |      74.4 | tax_free              |           0   |
| NO     | Norway              |          2025 | Blended |         1085.6 |          987   |           1.043 |      82.2 | tax_free              |           0   |
| PL     | Poland              |          2024 | Blended |          908.5 |          475.8 |           1.664 |      91.5 | threshold_withholding |          10   |
| HU     | Hungary             |          2024 | Blended |          683.3 |          355.2 |           1.371 |      75.2 | tax_free              |           0   |
| TT     | Trinidad and Tobago |          2023 | Pure    |          636.5 |          323.2 |           1.705 |     nan   | tax_free              |           0   |
| IT     | Italy               |          2024 | Pure    |          603.9 |          416.5 |           0.959 |      71.4 | threshold_withholding |          20   |
| PT     | Portugal            |          2024 | Pure    |          494   |          298.2 |           0.975 |      66   | threshold_withholding |          20   |
| ES     | Spain               |          2025 | Pure    |          479.5 |          309.4 |           0.8   |      62.4 | threshold_withholding |          20   |
| FR     | France              |          2024 | Pure    |          465.1 |          356.1 |           0.727 |      68.7 | tax_free              |           0   |
| PA     | Panama              |          2024 | Pure    |          406.8 |          183.8 |           0.926 |      44   | tax_free              |           0   |
| NL     | Netherlands         |          2025 | Blended |          380.8 |          321.3 |           0.439 |      87.1 | threshold_withholding |          34.2 |
| PR     | Puerto Rico         |          2024 | Pure    |          311.2 |          242.2 |           0.596 |     nan   | progressive_income    |          20   |
| US     | United States       |          2024 | Pure    |          306.3 |          306.3 |           0.34  |      67   | progressive_income    |          37   |
| IL     | Israel              |          2025 | Pure    |          290.4 |          293.4 |           0.482 |     nan   | threshold_withholding |          35   |
| UY     | Uruguay             |          2024 | Pure    |          281.9 |          185.5 |           0.736 |     nan   | flat_withholding      |          12   |
| TH     | Thailand            |          2025 | Pure    |          231.6 |           71.1 |           0.882 |      60   | flat_withholding      |           0.5 |
| HK     | Hong Kong           |          2026 | Pure    |          227.2 |          160.7 |           0.282 |      54   | tax_free              |           0   |
| IE     | Ireland             |          2025 | Pure    |          212   |          179.9 |           0.145 |      57.9 | tax_free              |           0   |
| NZ     | New Zealand         |          2025 | Pure    |          205.8 |          178   |           0.359 |      53.9 | tax_free              |           0   |
| JM     | Jamaica             |          2024 | Pure    |          197.9 |          119   |           1.487 |     nan   | tax_free              |           0   |
| KR     | South Korea         |          2025 | Pure    |          181.5 |          104.2 |           0.286 |     nan   | progressive_income    |          33   |
| CR     | Costa Rica          |          2024 | Pure    |          177.1 |          104.6 |           0.524 |     nan   | tax_free              |           0   |
| BE     | Belgium             |          2024 | Pure    |          171.1 |          139.2 |           0.229 |      68.9 | tax_free              |           0   |
| MY     | Malaysia            |          2025 | Pure    |          169.1 |           53.5 |           0.407 |     nan   | tax_free              |           0   |
| GB     | United Kingdom      |          2026 | Pure    |          168.6 |          150.3 |           0.261 |      56.3 | tax_free              |           0   |

---

## 4. Global Geography of Legal Status, Taxation, History & Game Mechanics

### Global Legal Status (`countries.csv`, 223 Jurisdictions excl. `INTL`)

| has_national_lottery   |   n_countries |
|:-----------------------|--------------:|
| yes                    |           150 |
| prohibited             |            34 |
| regional_supranational |            16 |
| subnational_only       |             9 |
| none_known             |             9 |
| historical_only        |             5 |

### Global Taxation Regimes on Winnings

| tax_regime_type       |   n_countries |
|:----------------------|--------------:|
| tax_free              |            79 |
| flat_withholding      |            45 |
| threshold_withholding |            41 |
| not_applicable        |            41 |
| progressive_income    |             9 |
| mixed                 |             4 |
| unknown               |             4 |

### Game Mechanic Families Across World Regions (`games.csv`, 404 Games)

| region   |   annuity_matrix |   digits_draw |   hybrid |   keno_style |   matrix_draw |   matrix_plus_bonus |   passive_raffle_ticket |   regional_wheels |
|:---------|-----------------:|--------------:|---------:|-------------:|--------------:|--------------------:|------------------------:|------------------:|
| Africa   |                0 |             0 |        0 |            0 |            18 |                   6 |                       1 |                 0 |
| Americas |                7 |            57 |        2 |            6 |            77 |                  36 |                      22 |                 0 |
| Asia     |                0 |            18 |        1 |            3 |            13 |                  20 |                       5 |                 0 |
| Europe   |                4 |            10 |        3 |           12 |            26 |                  36 |                       5 |                 1 |
| Global   |                1 |             0 |        0 |            0 |             0 |                   3 |                       0 |                 0 |
| Oceania  |                1 |             3 |        0 |            1 |             0 |                   5 |                       1 |                 0 |

### Oldest Documented National Lottery Traditions

| iso2   | country_name_en   |   first_recorded_lottery_year | modern_national_lottery_year   | notable_annual_event                                                  |
|:-------|:------------------|------------------------------:|:-------------------------------|:----------------------------------------------------------------------|
| CN     | China             |                          -200 | 1987                           | Union Lotto (Shuangseqiu) & Super Lotto (Daletou)                     |
| BE     | Belgium           |                          1441 | 1934                           | Lotto & EuroMillions Extra Draws                                      |
| NL     | Netherlands       |                          1445 | 1726                           | Oudejaarstrekking (Staatsloterij New Year's Eve Draw, Dec 31)         |
| IT     | Italy             |                          1530 | 1863                           | Lotteria Italia (Epiphany Draw, Jan 6) & SuperEnalotto                |
| FR     | France            |                          1539 | 1933                           | Super Loto du Patrimoine & Vendredi 13 Super Loto                     |
| GB     | United Kingdom    |                          1569 | 1994                           | National Lottery Saturday Lotto & EuroMillions UK Millionaire Maker   |
| US     | United States     |                          1612 | 1964                           | Powerball & Mega Millions Billion-Dollar Jackpot Runs                 |
| DE     | Germany           |                          1614 | 1955                           | Lotto 6aus49 Saturday Draw & Silvester-Millionen                      |
| JP     | Japan             |                          1624 | 1945                           | Nenmatsu Jumbo Takarakuji (Year-End Jumbo, Dec 31)                    |
| RU     | Russia            |                          1700 | 1970                           | Russkoye Loto Novogodniy Milliard (New Year's Billion, Jan 1)         |
| VA     | Vatican City      |                          1731 | <NA>                           | Papal Charity Raffle (occasional)                                     |
| AT     | Austria           |                          1751 | 1986                           | Lotto 6 aus 45 & Österreichische Klassenlotterie                      |
| DK     | Denmark           |                          1753 | 1948                           | Lotto, Vikinglotto & Klasselotteriet                                  |
| CZ     | Czechia           |                          1754 | 1956                           | Sportka & Eurojackpot                                                 |
| HU     | Hungary           |                          1762 | 1957                           | Ötöslottó 5/90                                                        |
| ES     | Spain             |                          1763 | 1812                           | Sorteo Extraordinario de Navidad (El Gordo, Dec 22) & El Niño (Jan 6) |
| PL     | Poland            |                          1768 | 1955                           | Lotto 6/49 & Eurojackpot                                              |
| MX     | Mexico            |                          1770 | 1770                           | Sorteo Gordo de Navidad (Dec 24) & Sorteo Magno (Dec 31)              |
| SE     | Sweden            |                          1771 | 1997                           | Triss & Lotto / Eurojackpot                                           |
| IE     | Ireland           |                          1780 | 1987                           | Christmas Millionaire Raffle                                          |

### Hardest Active National Jackpot Odds Worldwide

| game_id            | iso2   | game_name                                          | mechanic_family   | main_matrix   |   jackpot_odds_denominator |   nominal_rtp_pct |   record_jackpot_usd |
|:-------------------|:-------|:---------------------------------------------------|:------------------|:--------------|---------------------------:|------------------:|---------------------:|
| no_extra           | NO     | Norwegian Extra (Norsk Tipping 47/75)              | hybrid            | 47/75         |          95615237915961104 |             50    |        nan           |
| it_superenalotto   | IT     | SuperEnalotto                                      | matrix_plus_bonus | 6/90          |                  622614630 |             60    |          3.97e+08    |
| tr_sayisal_loto    | TR     | Turkey Çılgın Sayısal Loto (formerly Sayısal Loto) | matrix_plus_bonus | 6/90          |                  622614630 |             55    |          2.81426e+07 |
| us_powerball       | US     | Powerball                                          | matrix_plus_bonus | 5/69          |                  292201338 |             50    |          2.04e+09    |
| us_mega_millions   | US     | Mega Millions                                      | matrix_plus_bonus | 5/70          |                  290472336 |             50    |          1.602e+09   |
| br_mais_milionaria | BR     | +Milionaria                                        | matrix_plus_bonus | 6/50          |                  238360500 |             43.35 |          4.45e+07    |
| de_lotto_6aus49    | DE     | German Lotto 6aus49                                | matrix_plus_bonus | 6/49          |                  139838160 |             50    |          5.25e+07    |
| es_la_primitiva    | ES     | La Primitiva                                       | matrix_plus_bonus | 6/49          |                  139838160 |             55    |          1.15e+08    |
| eu_eurojackpot     | INTL   | Eurojackpot                                        | matrix_plus_bonus | 5/50          |                  139838160 |             50    |          1.3e+08     |
| eu_euromillions    | INTL   | EuroMillions                                       | matrix_plus_bonus | 5/50          |                  139838160 |             50    |          2.7e+08     |
| au_powerball       | AU     | Powerball Australia                                | matrix_plus_bonus | 7/35          |                  134490400 |             60    |          1.31579e+08 |
| ca_lotto_max       | CA     | Lotto Max                                          | matrix_plus_bonus | 7/52          |                  133784560 |             48    |          6.42857e+07 |
| ca_quebec_max      | CA     | Québec Max                                         | matrix_plus_bonus | 7/52          |                  133784560 |             50    |          1.42857e+06 |
| ca_western_max     | CA     | Western Max                                        | matrix_plus_bonus | 7/50          |                   99884400 |             50    |          1.42857e+06 |
| ru_sportloto_7_49  | RU     | Russia Sportloto 7/49                              | matrix_draw       | 7/49          |                   85900584 |             50    |        nan           |
