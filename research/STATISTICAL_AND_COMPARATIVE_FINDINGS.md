# Lottery Atlas — Global Statistical, Economic & Comparative Findings

Generated reproducibly from `data/db/lottery_atlas.duckdb` covering **612,146 verified historical draws** across **166 games** in **47 jurisdictions** (`1812-12-18` to `2026-12-22`), **224 sovereign states & territories**, **256 operators**, **766 audited operator-year financial records**, **220 catalogued games**, **338 exact rule regimes**, and **391 historical milestones (`205 BCE – 2026`)**.

---

## 1. Are National Lottery Draws Really Uniform? (283 Regime-Segmented Tests)

Every game with historical draws was strictly segmented by **`game_rule_regimes`** so matrix changes (e.g., Powerball's 7 regimes, UK Lotto `6/49→6/59`, EuroMillions `2/9→2/11→2/12`, Israel's 9 regimes, Peru's 6 regimes) are NEVER pooled. For every matrix draw of $k$ balls without replacement from $N$, we apply Joe's (1993) exact finite-population without-replacement variance correction $\frac{N-1}{N-k}$ to Pearson's $\chi^2$, and control false discoveries across all tested regimes using **Benjamini–Hochberg FDR** ($\alpha = 0.05$).

### Headline Randomness Audit
- **Main-ball / passive-digit regimes tested ($n \ge 20$):** **283** across **165 games**.
- **Nominal $p < 0.05$ (before multiple-testing control):** **31/283** (11.0%, vs. 5.0% expected under pure global uniformity).
- **Statistically significant after BH-FDR ($q < 0.05$):** **ONLY 2/283** (`cn_dlt_r01` and `br_lotofacil_r01`).
- **Independent bonus-ball drums tested (separating Spanish dual-drum Reintegro and excluding Lototurf's live horse race):** **73** regimes → **3** with raw $p < 0.05$, **0/73 rejecting uniformity after BH-FDR ($q < 0.05$)**!
- **Temporal independence (Lag-1 repeat test vs. exact $k^2/N$):** **10/232** at nominal $p < 0.05$ (4.3% — indistinguishable from pure i.i.d. independence).
- **Sum-of-balls hypergeometric mean test:** **19/256** at nominal $p < 0.05$.

### Top 15 Lowest Main-Uniformity $p$-Values Globally

| game_id               | regime_id                             | iso2   | analysis_type        |   n_draws | main_range         |   main_chi2_exact |   main_df |   main_p_value |   main_q_value_fdr | reject_uniform_fdr_05   |   hottest_ball |   hottest_z |   coldest_ball |   coldest_z |
|:----------------------|:--------------------------------------|:-------|:---------------------|----------:|:-------------------|------------------:|----------:|---------------:|-------------------:|:------------------------|---------------:|------------:|---------------:|------------:|
| cn_dlt                | cn_dlt_r01                            | CN     | matrix_balls         |      2964 | 1-35               |           99.2485 |        34 |       2.64e-08 |           7.48e-06 | True                    |             29 |       4.439 |             16 |      -3.329 |
| br_lotofacil          | br_lotofacil_r01                      | BR     | matrix_balls         |      3860 | 1-25               |           55.0342 |        24 |       0.00031  |           0.0438   | True                    |             20 |       2.924 |             16 |      -3.417 |
| fi_lotto              | fi_lotto_r03                          | FI     | matrix_balls         |       275 | 1-37               |           64.4659 |        36 |       0.00247  |           0.1949   | False                   |              3 |       3.537 |             28 |      -2.468 |
| br_mega_sena          | br_mega_sena_r01                      | BR     | matrix_balls         |      3099 | 1-60               |           93.6245 |        59 |       0.00275  |           0.1949   | False                   |             10 |       3.299 |             26 |      -3.587 |
| vn_vietlott_lotto_535 | vn_vietlott_lotto_535_r01             | VN     | matrix_balls         |      1082 | 1-35               |           58.441  |        34 |       0.00568  |           0.2751   | False                   |             10 |       2.644 |             12 |      -2.656 |
| cn_ssq                | cn_ssq_r01                            | CN     | matrix_balls         |      3543 | 1-33               |           55.3143 |        32 |       0.00643  |           0.2751   | False                   |             14 |       2.388 |             33 |      -2.621 |
| tr_on_numara          | tr_on_numara_r01                      | TR     | matrix_balls         |       657 | 1-80               |          112.43   |        79 |       0.00803  |           0.2751   | False                   |             77 |       3.174 |             23 |      -3.03  |
| ph_grand_lotto_655    | ph_grand_lotto_655_r01                | PH     | matrix_balls         |       773 | 1-55               |           82.0985 |        54 |       0.00816  |           0.2751   | False                   |             42 |       3.423 |             18 |      -1.999 |
| cn_csl_pl5            | cn_csl_pl5_r01                        | CN     | matrix_balls         |      7816 | 0-9                |           21.7948 |         9 |       0.00955  |           0.2751   | False                   |              4 |       3.423 |              0 |      -2.141 |
| ca_ontario_49         | ca_ontario_49_r01                     | CA     | matrix_balls         |      1740 | 1-49               |           73.5108 |        48 |       0.01036  |           0.2751   | False                   |             46 |       3.286 |             25 |      -2.272 |
| mx_melate             | mx_melate_r04                         | MX     | matrix_balls         |       211 | 1-51               |           75.0816 |        50 |       0.01239  |           0.2751   | False                   |             32 |       3.029 |             37 |      -2.313 |
| es_el_gordo_navidad   | es_el_gordo_navidad_all_terminaciones | ES     | passive_ending_digit |       215 | 0-9 (ending digit) |           20.8605 |         9 |       0.01328  |           0.2751   | False                   |              5 |       2.387 |              1 |      -3.069 |
| us_powerball          | us_powerball_r05                      | US     | matrix_balls         |       316 | 1-59               |           84.3923 |        58 |       0.01341  |           0.2751   | False                   |             20 |       4.084 |             29 |      -2.783 |
| ae_lucky_day          | ae_lucky_day_r01                      | AE     | matrix_balls         |       118 | 1-31               |           49.6102 |        30 |       0.01361  |           0.2751   | False                   |             20 |       3.766 |              3 |      -2.293 |
| bg_toto_6_49          | bg_toto_6_49_r01                      | BG     | matrix_balls         |      1211 | 1-49               |           70.7622 |        48 |       0.01793  |           0.3239   | False                   |             34 |       2.78  |             40 |      -3.795 |

### Top 10 Lowest Independent Bonus-Drum $p$-Values Globally (0 FDR Rejections)

| game_id            | regime_id              | iso2   |   bonus_n_draws |   bonus_pick_m |   bonus_pool_b |   bonus_chi2_exact |   bonus_p_value |   bonus_q_value_fdr | reject_bonus_uniform_fdr_05   |
|:-------------------|:-----------------------|:-------|----------------:|---------------:|---------------:|-------------------:|----------------:|--------------------:|:------------------------------|
| eu_euromillions    | eu_euromillions_r02    | INTL   |             562 |              2 |             11 |            20.4172 |         0.02554 |              0.8251 | False                         |
| pr_revancha_x2     | pr_revancha_x2_r01     | PR     |             241 |              1 |             15 |            25.3278 |         0.03147 |              0.8251 | False                         |
| ca_daily_grand     | ca_daily_grand_r01     | CA     |            1060 |              1 |              7 |            13.6415 |         0.03391 |              0.8251 | False                         |
| us_powerball       | us_powerball_r04       | US     |             350 |              1 |             42 |            54.16   |         0.08172 |              0.891  | False                         |
| us_mega_millions   | us_mega_millions_r01   | US     |             172 |              1 |             25 |            33.5233 |         0.09351 |              0.891  | False                         |
| es_bonoloto        | es_bonoloto_r02        | ES     |            8512 |              1 |             10 |            14.5296 |         0.10469 |              0.891  | False                         |
| us_mega_millions   | us_mega_millions_r03   | US     |             324 |              1 |             52 |            63.7531 |         0.10834 |              0.891  | False                         |
| do_leidsa_loto_mas | do_leidsa_loto_mas_r02 | DO     |              44 |              2 |             15 |            19.7273 |         0.13898 |              0.891  | False                         |
| au_powerball       | au_powerball_r03       | AU     |             348 |              1 |             20 |            25.6782 |         0.13941 |              0.891  | False                         |
| za_powerball       | za_powerball_r01       | ZA     |             892 |              1 |             20 |            25.3991 |         0.14782 |              0.891  | False                         |

---

## 2. Forensic Deep Dive: Three Standout Empirical Cases

### Case 1 — China Sports Lottery Super Lotto (`cn_dlt`, Daletou 5/35): A Verified $14\sigma$ Historical Rack-5 Anomaly (2007–2013)

Out of all **283** worldwide game-regimes tested, **China's Super Lotto (`cn_dlt`)** stands completely apart ($p = 2.6 \times 10^{-8}$, BH-FDR $q = 7.5 \times 10^{-6}$). A temporal changepoint audit reveals a stark structural break right at **Draw `13100` (`2013-08-28`)** — **100% independently cross-verified across 962/962 draws (0 mismatches)** between `17500.cn` and `datachart.500.com`:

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

### Case 2 — Brazil Caixa Lotofácil (`br_lotofacil`, 15/25) & Mega-Sena (`br_mega_sena`, 6/60)

- Because **Lotofácil** draws 15 of 25 balls without replacement, naive multinomial $\chi^2$ underestimates significance by a factor of $(25-1)/(25-15) = 2.40\times$. Applying Joe's (1993) exact correction yields $\chi^2_{24} = 55.03$ ($p = 0.00031$, borderline BH-FDR $q = 0.0438$ across 3,860 draws: ball `20` $z=+2.92$, ball `16` $z=-3.42$). Splitting cleanly in half shows `2003–2020` ($n=1,930$) was uniform ($p = 0.274$) while `2020–2026` ($n=1,930$) drives the deviation ($p = 0.0023$). Similarly, **Mega-Sena** ($n=3,099$) is uniform in `1996–2013` ($p = 0.308$) with a nominal dip in `2013–2026` ($p = 7.2 \times 10^{-5}$, not significant globally at FDR $q=0.195$). Both warrant ongoing ball-set monitoring rather than claims of structural bias.

### Case 3 — Spain's El Gordo de Navidad (`1812–2026`, 215 Draws) & Italy's 11 Ruote (`1939–2026`, 77,704 Draws)

- **El Gordo de Navidad (`1812–2026`, $n = 215$):** The famous Spanish folklore around *terminación* **`5`** (drawn **32 times**, 14.9%, $z = +2.39$) and *terminación* **`1`** (drawn only **8 times**, 3.7%, $z = -3.07$) produces nominal $\chi^2_9 = 20.86$ ($p = 0.0133$), which is **NOT significant after global FDR control** ($q = 0.275$). Exactly **2** five-digit numbers have repeated in 215 years (`15640` in 1956 & 1978; `20297` in 1903 & 2006) — completely consistent with birthday-paradox expectations under expanding ticket pools (`66k → 85k → 100k`). Meanwhile, **El Niño** (`1908–2026`, $n=119$, $p=0.287$) and **Brazil's Loteria Federal** (`1962–2026`, $n=6,109$, $p=0.925$) exhibit textbook ending-digit uniformity.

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
| BA      |      7434 | 1939-01-07..2026-12-19 |       114.09 |    0.0378 |
| CA      |      7334 | 1939-07-08..2026-12-19 |       104.77 |    0.1215 |
| FI      |      7427 | 1939-01-07..2026-12-19 |        89.76 |    0.4573 |
| GE      |      7406 | 1939-07-08..2026-12-19 |        70.95 |    0.9201 |
| MI      |      7431 | 1939-01-07..2026-12-19 |        88.15 |    0.5055 |
| NA      |      7429 | 1939-01-07..2026-12-19 |        83.58 |    0.6422 |
| PA      |      7407 | 1939-01-07..2026-12-19 |        77.35 |    0.8061 |
| RM      |      7432 | 1939-01-07..2026-12-19 |        77.4  |    0.805  |
| RN      |      3543 | 2005-05-04..2026-12-19 |        94.81 |    0.3171 |
| TO      |      7430 | 1939-01-07..2026-12-19 |       106.29 |    0.1021 |
| VE      |      7431 | 1939-01-07..2026-12-19 |       108.4  |    0.0794 |

---

## 3. Global Comparative Economics: Who Plays, How Much Is Distributed & Effective Post-Tax RTP

All country totals below exclude aggregate/umbrella entities (`us_state_lotteries_aggregate`, `cn_mof_lotteries_aggregate`, `eu_european_lotteries_aggregate`, `eu_allwyn_group`, `it_adm_public_gaming`) to prevent double-counting, and strictly separate **Gross Sales** reporters from IFRS **GGR (Net Gaming Revenue)** reporters (Nordics, CH, AT, GR, CZ). Note that multi-product state monopolies like **Singapore Pools** and **FDJ** include regulated sports betting/tote turnover in reported gross stakes.

### Top 25 Markets by Annual Gross Lottery Sales (USD)

| iso2   | country_name_en   | accounting_basis   |   fiscal_year |   sales_usd_B |   prizes_usd_B |   good_causes_usd_B |   rtp_pct |   top_tax_pct |   post_tax_rtp_pct |   sales_per_capita_usd |   sales_pct_gdp |
|:-------|:------------------|:-------------------|--------------:|--------------:|---------------:|--------------------:|----------:|--------------:|-------------------:|-----------------------:|----------------:|
| US     | United States     | GROSS_SALES        |          2024 |        104.68 |          70.17 |               29.66 |      67   |          37   |               42.2 |                  306.3 |           0.34  |
| CN     | China             | GROSS_SALES        |          2025 |         87.83 |         nan    |              nan    |     nan   |          20   |              nan   |                   62.4 |           0.45  |
| FR     | France            | GROSS_SALES        |          2024 |         24.56 |         nan    |                5.09 |     nan   |           0   |              nan   |                  356   |           0.727 |
| ES     | Spain             | GROSS_SALES        |          2024 |         14.31 |         nan    |                3.61 |      56.2 |          20   |               45   |                  289.9 |           0.749 |
| GB     | United Kingdom    | GROSS_SALES        |          2023 |         10.18 |         nan    |                2.34 |     nan   |           0   |              nan   |                  146.5 |           0.254 |
| SG     | Singapore         | GROSS_SALES        |          2025 |          9.72 |           7.23 |                2.18 |      74.4 |           0   |               74.4 |                 1590.1 |           1.609 |
| DE     | Germany           | GROSS_SALES        |          2024 |          9.26 |         nan    |                3.7  |     nan   |           0   |              nan   |                  110.9 |           0.181 |
| CA     | Canada            | GROSS_SALES        |          2025 |          8.41 |         nan    |                2.3  |     nan   |           0   |              nan   |                  202   |           0.362 |
| TH     | Thailand          | GROSS_SALES        |          2025 |          5.09 |         nan    |              nan    |      60   |           0.5 |               59.7 |                   71.1 |           0.882 |
| JP     | Japan             | GROSS_SALES        |          2024 |          5.02 |           2.33 |                1.82 |      46.4 |           0   |               46.4 |                   40.7 |           0.113 |
| BR     | Brazil            | GROSS_SALES        |          2024 |          4.81 |           1.63 |                2.25 |      34   |          30   |               23.8 |                   22.6 |           0.211 |
| KR     | South Korea       | GROSS_SALES        |          2024 |          4.36 |         nan    |              nan    |     nan   |          33   |              nan   |                   84.4 |           0.232 |
| TW     | Taiwan            | GROSS_SALES        |          2024 |          4    |         nan    |              nan    |     nan   |          20   |              nan   |                  nan   |         nan     |
| PT     | Portugal          | GROSS_SALES        |          2024 |          3.4  |           2.24 |              nan    |      66   |          20   |               52.8 |                  298.2 |           0.975 |
| HU     | Hungary           | GROSS_SALES        |          2024 |          3.38 |         nan    |              nan    |     nan   |           0   |              nan   |                  355.5 |           1.372 |
| AU     | Australia         | GROSS_SALES        |          2025 |          3.38 |         nan    |                1.83 |      45.9 |           0   |               45.9 |                  122.5 |           0.187 |
| IL     | Israel            | GROSS_SALES        |          2025 |          2.97 |         nan    |              nan    |     nan   |          35   |              nan   |                  293.4 |           0.482 |
| MY     | Malaysia          | GROSS_SALES        |          2025 |          1.93 |         nan    |              nan    |     nan   |           0   |              nan   |                   53.5 |           0.407 |
| BE     | Belgium           | GROSS_SALES        |          2024 |          1.66 |           1.14 |              nan    |      68.9 |           0   |               68.9 |                  139.2 |           0.229 |
| IN     | India             | GROSS_SALES        |          2024 |          1.42 |         nan    |              nan    |     nan   |          30   |              nan   |                    1   |           0.036 |
| TR     | Türkiye           | GROSS_SALES        |          2020 |          1.33 |         nan    |              nan    |     nan   |          20   |              nan   |                   15.5 |           0.083 |
| HK     | Hong Kong         | GROSS_SALES        |          2026 |          1.21 |           0.65 |                0.48 |      54   |           0   |               54   |                  160.7 |           0.282 |
| PH     | Philippines       | GROSS_SALES        |          2025 |          1.13 |         nan    |              nan    |      55   |          20   |               44   |                    9.7 |           0.232 |
| NZ     | New Zealand       | GROSS_SALES        |          2025 |          0.98 |         nan    |              nan    |     nan   |           0   |              nan   |                  184.4 |           0.372 |
| MX     | Mexico            | GROSS_SALES        |          2023 |          0.96 |         nan    |              nan    |     nan   |           7   |              nan   |                    7.3 |           0.052 |

### Top 20 Markets by Annual Gross Sales Per Capita (USD)

| iso2   | country_name_en     |   fiscal_year |   sales_per_capita_usd |   sales_pct_gdp |   sales_usd_B | tax_regime_type       |   top_tax_pct |
|:-------|:--------------------|--------------:|-----------------------:|----------------:|--------------:|:----------------------|--------------:|
| SG     | Singapore           |          2025 |                 1590.1 |           1.609 |          9.72 | tax_free              |             0 |
| FR     | France              |          2024 |                  356   |           0.727 |         24.56 | tax_free              |             0 |
| HU     | Hungary             |          2024 |                  355.5 |           1.372 |          3.38 | tax_free              |             0 |
| TT     | Trinidad and Tobago |          2023 |                  323.2 |           1.705 |          0.44 | tax_free              |             0 |
| US     | United States       |          2024 |                  306.3 |           0.34  |        104.68 | progressive_income    |            37 |
| PT     | Portugal            |          2024 |                  298.2 |           0.975 |          3.4  | threshold_withholding |            20 |
| IL     | Israel              |          2025 |                  293.4 |           0.482 |          2.97 | threshold_withholding |            35 |
| ES     | Spain               |          2024 |                  289.9 |           0.749 |         14.31 | threshold_withholding |            20 |
| PR     | Puerto Rico         |          2024 |                  242.2 |           0.596 |          0.77 | progressive_income    |            20 |
| CA     | Canada              |          2025 |                  202   |           0.362 |          8.41 | tax_free              |             0 |
| UY     | Uruguay             |          2024 |                  185.5 |           0.736 |          0.63 | flat_withholding      |            12 |
| NZ     | New Zealand         |          2025 |                  184.4 |           0.372 |          0.98 | tax_free              |             0 |
| PA     | Panama              |          2024 |                  183.8 |           0.926 |          0.84 | tax_free              |             0 |
| HK     | Hong Kong           |          2026 |                  160.7 |           0.282 |          1.21 | tax_free              |             0 |
| GB     | United Kingdom      |          2023 |                  146.5 |           0.254 |         10.18 | tax_free              |             0 |
| BE     | Belgium             |          2024 |                  139.2 |           0.229 |          1.66 | tax_free              |             0 |
| AU     | Australia           |          2025 |                  122.5 |           0.187 |          3.38 | tax_free              |             0 |
| JM     | Jamaica             |          2024 |                  119   |           1.487 |          0.34 | tax_free              |             0 |
| DE     | Germany             |          2024 |                  110.9 |           0.181 |          9.26 | tax_free              |             0 |
| CR     | Costa Rica          |          2024 |                  104.6 |           0.524 |          0.54 | tax_free              |             0 |

---

## 4. Global Geography of Legal Status, Taxation, History & Game Mechanics

### Global Legal Status (`countries.csv`, 223 Jurisdictions excl. `INTL`)

| has_national_lottery   |   n_countries |
|:-----------------------|--------------:|
| yes                    |           143 |
| none_known             |            32 |
| prohibited             |            27 |
| regional_supranational |            12 |
| subnational_only       |             9 |

### Global Taxation Regimes on Winnings

| tax_regime_type       |   n_countries |
|:----------------------|--------------:|
| unknown               |            82 |
| tax_free              |            58 |
| not_applicable        |            25 |
| threshold_withholding |            24 |
| flat_withholding      |            24 |
| progressive_income    |             8 |
| mixed                 |             2 |

### Game Mechanic Families Across World Regions (`games.csv`, 220 Games)

| region   |   annuity_matrix |   digits_draw |   hybrid |   keno_style |   matrix_draw |   matrix_plus_bonus |   passive_raffle_ticket |   regional_wheels |
|:---------|-----------------:|--------------:|---------:|-------------:|--------------:|--------------------:|------------------------:|------------------:|
| Africa   |                0 |             0 |        0 |            0 |            14 |                   6 |                       1 |                 0 |
| Americas |                3 |            11 |        2 |            2 |            20 |                  29 |                      21 |                 0 |
| Asia     |                0 |            14 |        0 |            2 |            10 |                  18 |                       5 |                 0 |
| Europe   |                2 |             1 |        2 |            3 |            15 |                  24 |                       4 |                 1 |
| Global   |                1 |             0 |        0 |            0 |             0 |                   3 |                       0 |                 0 |
| Oceania  |                1 |             0 |        0 |            0 |             0 |                   4 |                       1 |                 0 |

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
| it_superenalotto   | IT     | SuperEnalotto                                      | matrix_plus_bonus | 6/90          |                  622614630 |             60    |          3.97e+08    |
| tr_sayisal_loto    | TR     | Turkey Çılgın Sayısal Loto (formerly Sayısal Loto) | matrix_plus_bonus | 6/90          |                  622614630 |            nan    |        nan           |
| us_powerball       | US     | Powerball                                          | matrix_plus_bonus | 5/69          |                  292201338 |             50    |          2.04e+09    |
| us_mega_millions   | US     | Mega Millions                                      | matrix_plus_bonus | 5/70          |                  290472336 |             50    |          1.602e+09   |
| br_mais_milionaria | BR     | +Milionaria                                        | matrix_plus_bonus | 6/50          |                  238360500 |             43.35 |          4.45e+07    |
| de_lotto_6aus49    | DE     | German Lotto 6aus49                                | matrix_plus_bonus | 6/49          |                  139838160 |             50    |          5.25e+07    |
| es_la_primitiva    | ES     | La Primitiva                                       | matrix_plus_bonus | 6/49          |                  139838160 |             55    |          1.15e+08    |
| eu_eurojackpot     | INTL   | Eurojackpot                                        | matrix_plus_bonus | 5/50          |                  139838160 |             50    |          1.3e+08     |
| eu_euromillions    | INTL   | EuroMillions                                       | matrix_plus_bonus | 5/50          |                  139838160 |             50    |          2.7e+08     |
| au_powerball       | AU     | Powerball Australia                                | matrix_plus_bonus | 7/35          |                  134490400 |             60    |          1.31579e+08 |
| ca_lotto_max       | CA     | Lotto Max                                          | matrix_plus_bonus | 7/52          |                  133784560 |             48    |          6.42857e+07 |
| au_oz_lotto        | AU     | Oz Lotto                                           | matrix_plus_bonus | 7/47          |                   62891499 |             60    |          7.36659e+07 |
| eu_vikinglotto     | INTL   | Vikinglotto                                        | matrix_plus_bonus | 6/48          |                   61357560 |             50    |          3.8e+07     |
| nz_lotto_powerball | NZ     | Lotto NZ & Powerball                               | matrix_plus_bonus | 6/40          |                   53737320 |             55    |          3.32289e+07 |
| tr_super_loto      | TR     | Turkey Süper Loto                                  | matrix_draw       | 6/60          |                   50063860 |            nan    |          3.6e+07     |
