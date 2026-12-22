# Lottery Atlas — State Fiscal Capture, Game Profitability, Hardware Forensics & Affordability Findings

Computed reproducibly from `lottery_atlas.duckdb` (**24 canonical source tables + derived analytics**, **3,049,141 draw records** [`3,033,356` primary non-duplicate draws] across **573 games** and **120 jurisdictions**, **343,903 draws with verified `jackpot_winners`**, and **755 regime-segmented statistical tests**).

---

## 1. How Much Money Does the State Really Capture? (Decomposed Fiscal Audit)

Our `state_fiscal_capture` table audits **82 sovereign nations/territories** (spanning fiscal years `2022–2026`, summing to **$104.40B** across latest available years) plus **all 45 active US lottery states** (**$29.66B** in FY2024 = **2.01%** of all 50-state tax revenue, **2.10%** of the 45 lottery states' tax revenue, and **0.94%** against the national federal+state baseline). **Never add the sovereign and US-state totals together**: `us_national_2024` equals the sum of the 45 state rows.

### Top 15 Sovereign Economies by Total Annual State Capture (USD, Mixed Latest FYs)

| ISO2   | Country        |   FY | Total Capture   | Direct Transfer   | Operator Tax   | Winner Tax   | % of Sales   | % of Gov Tax   | Scope                 |
|:-------|:---------------|-----:|:----------------|:------------------|:---------------|:-------------|:-------------|:---------------|:----------------------|
| US     | United States  | 2024 | $29.66B         | $29.66B           | —              | —            | 28.33%       | 0.94%          | blended_casino_sports |
| CN     | China          | 2024 | $22.37B         | $22.37B           | —              | —            | 25.83%       | 1.70%          | pure_lottery          |
| FR     | France         | 2024 | $5.09B          | $216.5M           | $4.87B         | $0           | 20.70%       | 0.71%          | pure_lottery          |
| IT     | Italy          | 2024 | $4.97B          | $3.80B            | —              | $1.16B       | 20.24%       | 0.81%          | pure_lottery          |
| ES     | Spain          | 2024 | $3.95B          | $2.73B            | $878.9M        | $340.9M      | 27.61%       | 1.53%          | pure_lottery          |
| DE     | Germany        | 2025 | $3.73B          | $1.71B            | $2.02B         | $0           | 39.76%       | 0.68%          | pure_lottery          |
| GB     | United Kingdom | 2026 | $3.48B          | $2.22B            | $1.25B         | $0           | 33.28%       | 0.32%          | pure_lottery          |
| CA     | Canada         | 2025 | $3.39B          | $3.39B            | —              | $0           | —            | 1.07%          | blended_casino_sports |
| BR     | Brazil         | 2024 | $2.25B          | $1.86B            | —              | $382.3M      | 46.71%       | 0.67%          | pure_lottery          |
| SG     | Singapore      | 2025 | $2.18B          | $440.0M           | $1.74B         | $0           | 22.48%       | 2.67%          | blended_casino_sports |
| KR     | South Korea    | 2025 | $2.18B          | $2.18B            | —              | —            | 40.56%       | 0.88%          | pure_lottery          |
| VN     | Vietnam        | 2024 | $1.96B          | $1.96B            | —              | —            | 32.21%       | 2.85%          | pure_lottery          |
| JP     | Japan          | 2024 | $1.82B          | $1.82B            | —              | $0           | 36.19%       | 0.37%          | pure_lottery          |
| TH     | Thailand       | 2025 | $1.54B          | $1.54B            | —              | —            | 30.17%       | 1.75%          | pure_lottery          |
| AU     | Australia      | 2025 | $1.34B          | $245.0M           | $1.10B         | $0           | 20.13%       | 0.32%          | pure_lottery          |

### Steepest Fiscal Extraction on Gross Sales (Excl. GGR-Only & Mixed-Denominator Reporters)

| ISO2   | Country                      |   FY | Gross Sales   | Total Capture   | Capture % Sales   | Primary Earmark         | Scope        |
|:-------|:-----------------------------|-----:|:--------------|:----------------|:------------------|:------------------------|:-------------|
| BR     | Brazil                       | 2024 | $4.81B        | $2.25B          | 46.71%            | health_social_welfare   | pure_lottery |
| KR     | South Korea                  | 2025 | $5.38B        | $2.18B          | 40.56%            | health_social_welfare   | pure_lottery |
| HK     | Hong Kong                    | 2026 | $1.21B        | $482.1M         | 40.00%            | health_social_welfare   | pure_lottery |
| DE     | Germany                      | 2025 | $9.38B        | $3.73B          | 39.76%            | mixed_good_causes       | pure_lottery |
| CL     | Chile                        | 2023 | $182.8M       | $71.8M          | 39.29%            | mixed_good_causes       | pure_lottery |
| IS     | Iceland                      | 2024 | $65.0M        | $24.8M          | 38.19%            | sports_culture_heritage | pure_lottery |
| JP     | Japan                        | 2024 | $5.02B        | $1.82B          | 36.19%            | local_municipal_works   | pure_lottery |
| IN     | India (Kerala State Lottery) | 2025 | $1.58B        | $550.5M         | 34.75%            | health_social_welfare   | pure_lottery |
| PH     | Philippines                  | 2025 | $1.13B        | $387.8M         | 34.26%            | health_social_welfare   | pure_lottery |
| GB     | United Kingdom               | 2026 | $10.45B       | $3.48B          | 33.28%            | mixed_good_causes       | pure_lottery |
| VN     | Vietnam                      | 2024 | $6.07B        | $1.96B          | 32.21%            | local_municipal_works   | pure_lottery |
| TH     | Thailand                     | 2025 | $5.09B        | $1.54B          | 30.17%            | general_treasury        | pure_lottery |

*(Among `ggr_only_basis` economies [`n=11`], state capture as % of GGR is: **67.51%** in Switzerland (`CH`), **61.76%** in Finland (`FI`), **61.03%** in Denmark (`DK`), **50.00%** in Austria (`AT`), **43.45%** in Luxembourg (`LU`), **39.50%** in Malta (`MT`), **39.38%** in Greece (`GR`), **36.36%** in Czechia (`CZ`), **23.40%** in Sweden (`SE`), **23.23%** in Slovakia (`SK`), **22.50%** in Cyprus (`CY`). Canada `ca_national_2025` is excluded from `% of Sales` rankings because its national total blends gross sales and GGR.)*

### Most Lottery-Dependent Budgets (% of Total Government Tax Revenue)

#### Sovereign Nations (Top 12)

| ISO2   | Country      |   FY | State Capture   | % of Gov Tax   | Earmark               | Scope                 |
|:-------|:-------------|-----:|:----------------|:---------------|:----------------------|:----------------------|
| VN     | Vietnam      | 2024 | $1.96B          | 2.85%          | local_municipal_works | pure_lottery          |
| SG     | Singapore    | 2025 | $2.18B          | 2.67%          | mixed_good_causes     | blended_casino_sports |
| LB     | Lebanon      | 2023 | $42.4M          | 2.60%          | general_treasury      | pure_lottery          |
| BF     | Burkina Faso | 2023 | $67.3M          | 1.80%          | general_treasury      | blended_casino_sports |
| TH     | Thailand     | 2025 | $1.54B          | 1.75%          | general_treasury      | pure_lottery          |
| CN     | China        | 2024 | $22.37B         | 1.70%          | health_social_welfare | pure_lottery          |
| ES     | Spain        | 2024 | $3.95B          | 1.53%          | general_treasury      | pure_lottery          |
| JM     | Jamaica      | 2023 | $75.1M          | 1.48%          | mixed_good_causes     | blended_casino_sports |
| PA     | Panama       | 2024 | $89.7M          | 1.44%          | health_social_welfare | pure_lottery          |
| GR     | Greece       | 2024 | $978.6M         | 1.39%          | general_treasury      | ggr_only_basis        |
| PT     | Portugal     | 2024 | $969.5M         | 1.38%          | health_social_welfare | pure_lottery          |
| CA     | Canada       | 2025 | $3.39B          | 1.07%          | general_treasury      | blended_casino_sports |

#### US States (Top 12 by % of State Tax Revenue — FY2024 US Census)

| US State       | State Proceeds   | % of Sales   | % of State Tax   | Earmark               | Scope                 |
|:---------------|:-----------------|:-------------|:-----------------|:----------------------|:----------------------|
| West Virginia  | $512.4M          | 71.15%       | 7.32%            | mixed_good_causes     | blended_casino_sports |
| Rhode Island   | $374.3M          | 62.53%       | 7.08%            | general_treasury      | blended_casino_sports |
| South Dakota   | $182.9M          | 73.95%       | 6.83%            | general_treasury      | blended_casino_sports |
| Oregon         | $876.6M          | 65.21%       | 5.17%            | mixed_good_causes     | blended_casino_sports |
| New Hampshire  | $174.4M          | 30.72%       | 4.99%            | education             | blended_casino_sports |
| Georgia        | $1.32B           | 24.55%       | 3.91%            | education             | pure_lottery          |
| Florida        | $2.38B           | 26.95%       | 3.78%            | education             | pure_lottery          |
| South Carolina | $618.5M          | 27.90%       | 3.43%            | education             | pure_lottery          |
| Massachusetts  | $1.47B           | 24.01%       | 3.41%            | local_municipal_works | pure_lottery          |
| Michigan       | $1.19B           | 27.45%       | 3.07%            | education             | pure_lottery          |
| North Carolina | $1.19B           | 22.11%       | 3.03%            | education             | pure_lottery          |
| New York       | $3.62B           | 40.41%       | 3.02%            | education             | blended_casino_sports |

### Audited Winner-Tax Clawback Spotlights & Institutional Earmark Divide

- **Spain (`ES`, FY2024):** Total capture **$3.95B** (27.61% of sales; 1.53% of gov tax) = direct transfer $2.73B + operator tax $878.9M + winner-tax clawback **$340.9M**. *(Includes SELAE Treasury dividend, corporate income tax, AEAT 20% special prize tax, and ONCE social-mandate transfer; see `earmark_breakdown_notes` for statutory scope.)*
- **Brazil (`BR`, FY2024):** Total capture **$2.25B** (46.71% of sales; 0.67% of gov tax) = direct transfer $1.86B + operator tax — + winner-tax clawback **$382.3M**. *(Reconciled to CAIXA DF 2024 audited financial statements p. 21: R$10,043.75M Law 13,756 transfers + R$2,059.57M IRRF winner tax on R$25,908.89M gross sales.)*
- **Italy (`IT`, FY2024):** Total capture **$4.97B** (20.24% of sales; 0.81% of gov tax) = direct transfer $3.80B + operator tax — + winner-tax clawback **$1.16B**. *(Note: ADM Libro Blu `Imposta DL 50/2017` withholding line includes VLT/slot winnings alongside lotteries; direct lottery-only capture is 15.50% of lottery turnover.)*
- **Colombia (`CO`, FY2024):** Total capture **$62.6M** (28.33% of sales; 0.10% of gov tax) = direct transfer $36.9M + operator tax $11.2M + winner-tax clawback **$14.4M**. *(Computed from Coljuegos 2024 open-data ledger excluding non-lottery permanent betting and raffle codes.)*
- **Structural Earmark Divide:** **23 of 45 US lottery states (51.1%)** earmark proceeds primarily to **Education**, whereas sovereign nations predominantly route funds to **General Treasury** and **Health & Social Welfare**.

| primary_beneficiary_earmark   |   sovereign_nations |   us_states |
|:------------------------------|--------------------:|------------:|
| general_treasury              |                  33 |           8 |
| health_social_welfare         |                  19 |           1 |
| mixed_good_causes             |                  15 |           9 |
| sports_culture_heritage       |                  11 |           1 |
| local_municipal_works         |                   3 |           3 |
| education                     |                   1 |          23 |

---

## 2. Which Lottery Games & Product Categories Are Most Profitable for the State?

Auditing **225 game & product-category lines** across **42 countries and 68 canonical operators** (**208** non-aggregate, non-nested lines; **3** nested departmental subcomponents excluded from category sums; **99** non-nested canonical `game_id`s / **103** across all lines):

- **Draw Lotto (`draw_lotto`)** generates **1.88× more direct state profit (`$30.12B`)** than **Instant Scratch-Offs (`$16.00B`)** on audited sales of `$83.28B` vs. `$88.41B`, and **2.27× more profit** than **Sports Betting (`$13.27B`)** on `$104.96B` turnover.
- **Daily Digits (`Pick 3 / Pick 4 / Win 4 / Numbers`)** lead median net state profit margin at **39.68%** (peaking at **50.48%** audited Aid to Education in New York).

### Global Product-Category Profitability Hierarchy (Excl. Portfolio Aggregates & Nested Subcomponents)

| product_category   |   n_rows |   n_countries |   median_rtp_pct |   median_ggr_pct |   median_net_margin_pct |   median_post_tax_take_pct |   audited_sales_usd_B |   direct_state_profit_usd_B |
|:-------------------|---------:|--------------:|-----------------:|-----------------:|------------------------:|---------------------------:|----------------------:|----------------------------:|
| daily_digits       |       22 |             9 |             50   |             50   |                   39.68 |                      40.94 |                  7.07 |                        2.83 |
| draw_lotto         |       93 |            39 |             50   |             50   |                   37.52 |                      39.72 |                 83.28 |                       30.12 |
| annuity_and_addon  |        8 |             5 |             53.5 |             46.5 |                   36.93 |                      40.08 |                  3.28 |                        1.28 |
| keno_monitor       |       11 |             7 |             65   |             35   |                   26.53 |                      27.03 |                  8.67 |                        2.56 |
| passive_raffle     |       14 |             9 |             62.5 |             37.5 |                   23.95 |                      27.22 |                 22.17 |                        6.28 |
| instant_scratch    |       41 |            24 |             65   |             35   |                   20.6  |                      22    |                 88.41 |                       16    |
| sports_betting     |       19 |            16 |             80   |             20   |                   12.01 |                      12.01 |                104.96 |                       13.27 |

### Top 15 Individual Named Flagship Games by Direct Annual State Profit (USD)

| ISO2   | Game                                                                            | Category       | Sales   | RTP    | Pre-Tax Margin   | Post-Tax Take   | Direct State Profit   |
|:-------|:--------------------------------------------------------------------------------|:---------------|:--------|:-------|:-----------------|:----------------|:----------------------|
| CN     | China Lotto & Digital Games (Double Color Ball SSQ, Super Lotto DLT, 3D, PL3/5) | draw_lotto     | $24.85B | 51.00% | 36.00%           | 38.50%          | $8.95B                |
| VN     | Traditional Provincial Construction Lotteries (XSKT)                            | passive_raffle | $6.33B  | 50.00% | 32.22%           | 34.22%          | $2.04B                |
| KR     | Korea Lotto 6/45 (Donghaeng Lottery)                                            | draw_lotto     | $4.37B  | 50.00% | 42.00%           | 48.00%          | $1.83B                |
| DE     | German Lotto 6aus49 (DLTB 16 Länder)                                            | draw_lotto     | $3.79B  | 50.00% | 39.95%           | 39.95%          | $1.51B                |
| TH     | Thai Government Lottery (Salak Kin Baeng Rattaban — 6-Digit L6)                 | passive_raffle | $4.85B  | 60.00% | 28.77%           | 29.07%          | $1.40B                |
| IT     | Gioco del Lotto & 10eLotto (Physical + Online)                                  | draw_lotto     | $8.83B  | 71.02% | 13.66%           | 18.40%          | $1.21B                |
| DE     | EuroJackpot (Germany — DLTB 16 Länder)                                          | draw_lotto     | $2.81B  | 50.00% | 39.95%           | 39.95%          | $1.12B                |
| ES     | Sorteo Extraordinario de Navidad (El Gordo)                                     | passive_raffle | $3.79B  | 70.00% | 23.70%           | 28.25%          | $899.2M               |
| BR     | CAIXA Mega-Sena                                                                 | draw_lotto     | $2.08B  | 43.35% | 37.52%           | 46.96%          | $779.8M               |
| IT     | SuperEnalotto & GNTN (Giochi Numerici a Totalizzatore)                          | draw_lotto     | $2.02B  | 58.07% | 31.79%           | 37.79%          | $642.4M               |
| ES     | EuroMillions (Spain — SELAE)                                                    | draw_lotto     | $1.38B  | 50.00% | 43.70%           | 48.20%          | $602.6M               |
| ES     | La Primitiva                                                                    | draw_lotto     | $1.49B  | 55.00% | 38.70%           | 41.70%          | $576.4M               |
| US     | VA Retail Scratchers & Draw Games                                               | draw_lotto     | $2.45B  | 65.50% | 23.50%           | 28.00%          | $576.0M               |
| JP     | Takarakuji Loto 6                                                               | draw_lotto     | $1.46B  | 45.00% | 37.64%           | 37.64%          | $550.3M               |
| BR     | CAIXA Lotofácil                                                                 | draw_lotto     | $1.37B  | 43.35% | 37.52%           | 46.96%          | $515.2M               |

### Top 15 Individual Named Games by Net State Profit Margin (%)

| ISO2   | Game                                 | Category     | RTP    | Pre-Tax Margin   | Post-Tax Take   | Sales   |
|:-------|:-------------------------------------|:-------------|:-------|:-----------------|:----------------|:--------|
| US     | New York Lotto (6/59)                | draw_lotto   | 40.00% | 50.48%           | 56.98%          | $53.6M  |
| US     | New York Take 5                      | draw_lotto   | 40.00% | 50.48%           | 53.48%          | $192.7M |
| US     | New York Pick 10                     | daily_digits | 40.00% | 50.48%           | 52.48%          | $32.4M  |
| US     | New York Win 4                       | daily_digits | —      | 50.48%           | 50.98%          | $947.6M |
| US     | New York Numbers (Pick 3)            | daily_digits | —      | 50.48%           | 50.78%          | $884.0M |
| ES     | EuroMillions (Spain — SELAE)         | draw_lotto   | 50.00% | 43.70%           | 48.20%          | $1.38B  |
| SG     | Singapore Pools TOTO (6/49)          | draw_lotto   | 54.00% | 43.22%           | 43.22%          | —       |
| KR     | Korea Lotto 6/45 (Donghaeng Lottery) | draw_lotto   | 50.00% | 42.00%           | 48.00%          | $4.37B  |
| US     | Mega Millions (Massachusetts)        | draw_lotto   | 50.00% | 41.96%           | 49.96%          | $107.9M |
| US     | Powerball (Massachusetts)            | draw_lotto   | 50.00% | 41.96%           | 49.96%          | $93.6M  |
| US     | Powerball (Texas)                    | draw_lotto   | 50.00% | 41.86%           | 49.36%          | $558.6M |
| US     | Mega Millions (Texas)                | draw_lotto   | 50.00% | 41.86%           | 49.36%          | $376.6M |
| US     | Lotto Texas                          | draw_lotto   | 50.00% | 41.86%           | 46.86%          | $185.7M |
| US     | Powerball (Florida)                  | draw_lotto   | 50.00% | 41.66%           | 49.16%          | $750.9M |
| US     | Mega Millions (Florida)              | draw_lotto   | 50.00% | 41.66%           | 49.16%          | $450.1M |

### Intra-Country Profitability Spreads (Non-Nested Products Inside the Same Market)

| iso2   |   n_products | highest_margin_game                                                                          |   high_margin_pct | lowest_margin_game                                                                 |   low_margin_pct |   spread_pp |
|:-------|-------------:|:---------------------------------------------------------------------------------------------|------------------:|:-----------------------------------------------------------------------------------|-----------------:|------------:|
| US     |           65 | New York Win 4 (daily_digits)                                                                |             50.48 | NC Digital Instants (Online eInstants) (instant_scratch)                           |             8.5  |       41.98 |
| ES     |           11 | EuroMillions (Spain — SELAE) (draw_lotto)                                                    |             43.7  | ONCE Rascas (Instant Scratch-Offs) (instant_scratch)                               |             8.11 |       35.59 |
| HK     |            3 | Hong Kong Mark Six Lottery (HKJC) (draw_lotto)                                               |             40    | HKJC Football Betting (sports_betting)                                             |             7.72 |       32.28 |
| IT     |            4 | SuperEnalotto & GNTN (Giochi Numerici a Totalizzatore) (draw_lotto)                          |             31.79 | Italy Regulated Sports Betting (Physical + Online) (sports_betting)                |             2.96 |       28.83 |
| BR     |           12 | CAIXA Loteca (Football Pools) (sports_betting)                                               |             43.26 | CAIXA Lotex (Raspadinha Instantânea — Launched Nov 2024) (instant_scratch)         |            16.7  |       26.56 |
| FR     |            4 | EuroMillions (France — FDJ) (draw_lotto)                                                     |             37.1  | FDJ Sports Betting & Online Gaming BU (ParionsSport) (sports_betting)              |            12.35 |       24.75 |
| CN     |            4 | China Lotto & Digital Games (Double Color Ball SSQ, Super Lotto DLT, 3D, PL3/5) (draw_lotto) |             36    | China Sports Lottery — Quiz / Guessing Games (Jingcai) (sports_betting)            |            19    |       17    |
| GB     |            3 | EuroMillions (United Kingdom) (draw_lotto)                                                   |             40.04 | UK National Lottery Scratchcards & Instant Win Games (IWG) (instant_scratch)       |            25.04 |       15    |
| KR     |            2 | Korea Lotto 6/45 (Donghaeng Lottery) (draw_lotto)                                            |             42    | Korea Spitto Instant Scratch, Pension Lottery 720+ & e-Lotteries (instant_scratch) |            34.61 |        7.39 |
| DE     |            3 | German Lotto 6aus49 (DLTB 16 Länder) (draw_lotto)                                            |             39.95 | German Lotto 6aus49 (DLTB 16 Länder) (draw_lotto)                                  |            39.95 |        0    |

---

## 3. Draw Hardware vs. Empirical Randomness: Physical Air-Mix vs. Gravity Drums vs. Digital RNG

Linking our **262-game Hardware & RNG Registry** (`draw_hardware_and_rng.csv`, covering **78 of 120 draw jurisdictions** in this database) to `draw_statistics` matches **425 of 755 tested regimes** across **255 games** and **74 jurisdictions (1,838,743 primary draws)**. *(Note: multiple regimes within the same game or machine are not fully independent; hardware group comparisons are descriptive and cannot alone establish physical causality.)*

### Empirical Uniformity by Raw Draw Mechanism Type

| draw_mechanism_type         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   mean_reduced_chi2 |   pct_nominal_p05 |   n_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|--------------------:|------------------:|----------------:|---------------:|
| wooden_boxwood_brass_drum   |           3 |         3 |           371 |                1.4444 |              1.6553 |             33.33 |               1 |              0 |
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |              1.0564 |             25    |               1 |              0 |
| hybrid_physical_to_rng      |          57 |        28 |        276496 |                1.0372 |              1.2624 |             15.79 |               9 |              5 |
| pneumatic_air_mix           |         207 |       128 |       1010128 |                1.0132 |              1.0771 |             11.59 |              24 |              6 |
| digital_rng                 |          47 |        39 |        264892 |                0.9772 |              1.1607 |             10.64 |               5 |              1 |
| gravity_pick_drum           |         105 |        53 |        162047 |                0.9917 |              1.0736 |              8.57 |               9 |              1 |
| hardware_quantum_rng        |           2 |         2 |         16056 |                1.065  |              1.065  |              0    |               0 |              0 |

### Era-Resolved Uniformity (Splitting Hybrid Games into Pre-RNG Physical vs. Post-RNG Digital Regimes)

| effective_mechanism         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   pct_nominal_p05 |   n_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|------------------:|----------------:|---------------:|
| wooden_boxwood_brass_drum   |           3 |         3 |           371 |                1.4444 |             33.33 |               1 |              0 |
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |             25    |               1 |              0 |
| hybrid_spans_transition     |          22 |        22 |        186482 |                1.1799 |             22.73 |               5 |              4 |
| hybrid_pre_rng_physical     |          16 |         6 |         23140 |                1.112  |             18.75 |               3 |              1 |
| hybrid_mixed_span           |           8 |         6 |         62380 |                0.9782 |             12.5  |               1 |              0 |
| pneumatic_air_mix           |         207 |       128 |       1010128 |                1.0132 |             11.59 |              24 |              6 |
| digital_rng                 |          47 |        39 |        264892 |                0.9772 |             10.64 |               5 |              1 |
| gravity_pick_drum           |         105 |        53 |        162047 |                0.9917 |              8.57 |               9 |              1 |
| hardware_quantum_rng        |           2 |         2 |         16056 |                1.065  |              0    |               0 |              0 |
| hybrid_post_rng_digital     |          11 |         7 |          4494 |                0.8416 |              0    |               0 |              0 |

### Non-Parametric Comparisons Across Hardware Classes (Consistent Era-Resolved Comparator)

- **Pneumatic Air-Mix (`n=207`, `11.59%` nominal $p<0.05$) vs. Gravity-Pick Drum (`n=105`, `8.57%` nominal $p<0.05$):** Mann-Whitney on reduced $\chi^2/\text{df}$ two-sided $p = 0.5843$ (one-sided $p = 0.2921$); Fisher exact two-sided $p = 0.4444$ (one-sided $p = 0.2696$).
- **Pneumatic Air-Mix (`n=207`, `11.59%` nominal $p<0.05$) vs. Era-Resolved Digital/Quantum RNG (`n=60`, `8.33%` nominal $p<0.05$, combining `digital_rng`, `hardware_quantum_rng`, and `hybrid_post_rng_digital`):** Mann-Whitney two-sided $p = 0.7911$ (one-sided $p = 0.3956$); Fisher exact two-sided $p = 0.6384$ (one-sided $p = 0.3261$).

### Uniformity by Hardware Manufacturer / Vendor Class

| vendor_group            |   n_regimes |   n_games |   median_reduced_chi2 |   pct_nominal_p05 |   n_fdr_reject |
|:------------------------|------------:|----------:|----------------------:|------------------:|---------------:|
| Smartplay International |         198 |       105 |                0.9993 |              7.58 |              4 |
| Undisclosed / Other     |          86 |        52 |                1.0128 |             13.95 |              3 |
| Other Verified Vendor   |          81 |        69 |                0.9826 |             18.52 |              5 |
| Ryo Catteau             |          32 |        14 |                1.0423 |              3.12 |              0 |
| Akanis / WinTV / Editec |          24 |        11 |                1.0207 |             20.83 |              1 |
| SELAE Artisanal Brass   |           2 |         2 |                1.7607 |             50    |              0 |
| Szrek2Solutions (RNG)   |           2 |         2 |                1.1442 |              0    |              0 |

### Forensic Verification Status Summary (Full Details: [`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) & [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md))

1. **China `cn_dlt` (`2007-05..2013-08`, $n=962$ through Draw `13101`, `2013-08-31`):** First documented by Mingjie Zhang (`lottery.fateaudit.com`, Oct 2026, Super Lotto deposit `doi:10.5281/zenodo.23578009`); 962/962 dual-source verified (`17500.cn` vs. archived `500.com`); Rack 5 (`29–35`) exact hypergeometric $z = +14.58$ ($p = 3.81 \times 10^-45$); post-2013 period (`2013-09..2026`, $n=2,002$) $p = 0.414$.
2. **Lithuania `lt_jega` (`2006–2018`, peak `2006–2009`) — `CONFIRMED_DUAL_SOURCE`:** `1,252/1,252` exact match vs. `loterijos.net`; Main-6 vs. Bonus-1 frequency $r = -0.840$ (Pearson $p = 6.54 \times 10^{-9}$), monotonic `mod 4` bonus-share gradient (`9.70% -> 19.87%`).
3. **Latvia `lv_keno` (`2011–2016`, $n=6,549$) — `SINGLE_SOURCE_ARCHIVE_SPOT_CHECKED`:** Mirror archive (`LotteryExtreme`) with 10-ball block depletion (`11–20` exact hypergeometric $-9.23\sigma$, `31–40` $-7.19\sigma$); full archived second-source replay pending (prior manual spot-check summary removed from `sources_manifest`).
4. **Ivory Coast LONACI `ci_loto_bonheur_5_90` Digital (`2023–2026`) — `SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`:** Direct official `lotobonheur.ci` JSON API; pure LONACI Classic physical daytime draws (excluding overlapping Ghana draws, $n=7,511$) pass ($p = 0.76$), whereas Digital `2023–2026` ($n=5,412$) rejects at $p = 3.76 \times 10^{-53}$ (`r(WIN,MACH) = +0.576`). Single official operator feed; cause undetermined without independent RNG audit.
5. **Australia Lotterywest `au_super_66` (`1990–2004`) — `SINGLE_OFFICIAL_API_HISTORICAL`:** Direct official Lotterywest CSV API (`1990–2004` $p = 5.05 \times 10^{-11}$, 15/15 positive inter-barrel pairs $\bar{r}=+0.429$ [`1991–2005` $+0.401$]); `2006–2026` pooled $p = 0.208$. Archived full-window second-source verification for `1990–2004` is pending.
6. **Wave-4 Confirmed Dual-Source Signals:** **Canada Ontario `ca_ontario_daily_keno`** (`4,371/4,372` strict date+session match vs. `ca.lottonumbers.com`; pooled `2015–2019` already rejects at $p = 1.3 \times 10^{-8}$, peaking `2020-Q2..2024-Q4` at $p = 5.54 \times 10^{-52}$, returning to $p = 0.393$ in `2025–2026`), **Germany `de_spiel_77`** (`1,278/1,278` exact match vs. `dielottozahlende.net`; Wednesday `Pos 2–7` `2000–2012` $p = 1.29 \times 10^{-31}$), **Canada Québec `ca_quebec_banco`** (`3,653/3,653` vs. official Loto-Québec; `1994–2013` $p = 2.00 \times 10^{-11}$), and **Ukraine `ua_keno`** (`9,385/9,386` vs. `lotorezultaty.com.ua`, `Pos 1` $p = 1.60 \times 10^{-24}$).

---

## 4. Participation, Digital Channels, Published Suits Indices & Ticket Affordability

Across **78 countries** in `participation_and_demographics.csv` and **336 historical price milestones across 99 games and 78 jurisdictions (`1812–2026`)** in `ticket_price_history.csv`:

- **Digital Channel Distribution (`27` countries with reported shares):** Online share correlates positively with PPP GDP/capita (Spearman $\rho = 0.357$, $p = 0.0738$, $n = 26$ paired with World Bank PPP GDP/capita; not significant at $\alpha=0.05$).
- **Published National Suits Regressivity Indices (`8` studies):** All 8 documented national Suits indices in our catalog are negative (regressive), ranging from `-0.420` (Israel) to `-0.100` (Canada). *(These 8 published studies do not establish universal regressivity across unmeasured countries.)*
- **Latest-Price Affordability Spread (`est_wage_minutes_to_buy`, proxied via national GDP per hour worked, not direct median wages):** Across latest observations per game, the nominal spread is **314.1×** when including Costa Rica's full 10-fraction *entero* (`cr_loteria_nacional`, ~18 min per single fraction), or **295.5×** across single-entry plays.

### Online/Digital Channel Shares (All Reported Countries)

| iso2   | country_name_en   |   survey_year |   online_digital_sales_share_pct | adult_participation_annual_pct   | retail_pos_per_100k_adults   |
|:-------|:------------------|--------------:|---------------------------------:|:---------------------------------|:-----------------------------|
| NO     | Norway            |          2024 |                             81   | 61.8                             | 58.68                        |
| ZA     | South Africa      |          2024 |                             65   | 65.7                             | 18.71                        |
| FI     | Finland           |          2024 |                             60   | 70.0                             | —                            |
| SE     | Sweden            |          2024 |                             59   | 56.0                             | 57.37                        |
| GB     | United Kingdom    |          2024 |                             51   | 44.0                             | 75.38                        |
| DK     | Denmark           |          2024 |                             50   | —                                | 72.92                        |
| EE     | Estonia           |          2024 |                             50   | —                                | —                            |
| NZ     | New Zealand       |          2024 |                             46   | 55.2                             | 25.16                        |
| AU     | Australia         |          2024 |                             40.9 | 46.8                             | 19.12                        |
| CZ     | Czechia           |          2024 |                             39.5 | —                                | 82.02                        |
| HU     | Hungary           |          2024 |                             33   | —                                | 52.77                        |
| GR     | Greece            |          2024 |                             32   | —                                | 36.52                        |
| JP     | Japan             |          2022 |                             30   | 47.5                             | —                            |
| BE     | Belgium           |          2024 |                             27   | —                                | 66.95                        |
| DE     | Germany           |          2023 |                             24   | 30.0                             | 29.2                         |
| TH     | Thailand          |          2024 |                             24   | 45.4                             | 326.28                       |
| CH     | Switzerland       |          2024 |                             23   | 39.4                             | 103.42                       |
| IE     | Ireland           |          2024 |                             18.1 | 49.0                             | 95.88                        |
| FR     | France            |          2024 |                             14   | 34.2                             | 50.17                        |
| KR     | South Korea       |          2024 |                              5   | 56.5                             | 20.53                        |
| ES     | Spain             |          2024 |                              3   | 64.9                             | 25.27                        |
| PA     | Panama            |          2024 |                              0   | —                                | —                            |
| PR     | Puerto Rico       |          2024 |                              0   | —                                | —                            |
| CN     | China             |          2024 |                              0   | —                                | 16.81                        |
| IN     | India             |          2024 |                              0   | —                                | 13.52                        |
| TW     | Taiwan            |          2024 |                              0   | —                                | —                            |
| MY     | Malaysia          |          2024 |                              0   | —                                | 5.3                          |

### Published National Suits Regressivity Indices

| iso2   | country_name_en   |   suits_regressivity_index | suits_source_citation                                                                                                                                                                                                                                                                           |
|:-------|:------------------|---------------------------:|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| IL     | Israel            |                     -0.42  | Dahan (CESifo Working Paper / Bank of Israel), 'Using Spatial Distribution of Outlets to Estimate Gambling Incidence' (Israel National Lottery Lotto & Toto spatial Suits index = -0.42)                                                                                                        |
| US     | United States     |                     -0.31  | Suits (1977a) National Tax Journal 30:19-35 (-0.31 US state lotteries, cited in Crowley et al. 2012); Clotfelter & Cook (1987/1989) Selling Hope (-0.42 MD numbers); Combs, Kim & Spry (2008) (-0.13 to -0.34 MN); Kramer (2010) (-0.286 NYC); Oster (2004) NTJ (jackpot-dependent attenuation) |
| IE     | Ireland           |                     -0.27  | Crowley, Eakins & Jordan (2012), The Economic and Social Review 43(2):199-221 (Irish HBS 2004/05 disposable income = -0.27; total expenditure = -0.24)                                                                                                                                          |
| DE     | Germany           |                     -0.23  | Beckert & Lutter (2009), European Sociological Review 25(4):475-488, DOI: 10.1093/esr/jcn063 (cited in Crowley et al. 2012, ESR 43(2):213)                                                                                                                                                      |
| JP     | Japan             |                     -0.203 | Nagata & Takahashi (2026), IIAI Letters on Informatics and Interdisciplinary Research 7, DOI: 10.52731/liir.v007.554 (Japan Takarakuji baseline Suits index = -0.2027; range -0.1704 to -0.2363)                                                                                                |
| CH     | Switzerland       |                     -0.184 | Kohler (2016), Swiss Journal of Economics and Statistics 152(3):193-208, DOI: 10.1007/BF03399426 (SHS 2007 full sample = -0.184; past-year gamblers = -0.196; income elasticity = 0.199)                                                                                                        |
| AU     | Australia         |                     -0.112 | Worthington (2001), Public Finance Review 29(4):326-342, DOI: 10.1177/109114210102900403 (NSW traditional lottery = -0.112, lotto/instant = -0.082 converted to canonical Suits negative-regressive sign convention)                                                                            |
| CA     | Canada            |                     -0.1   | Livernois (1986), Canadian Tax Journal (-0.10 Canadian lotteries, cited in Crowley et al. 2012 ESR 43(2):213); regressivity corroborated by Kitchen & Powells (1991), Applied Economics 23:1845-1852                                                                                            |

### Latest Ticket Affordability Extremes (Minutes of GDP-Per-Hour-Worked Proxy)

#### Most Affordable Latest Entries (Bottom 10)

| iso2   | game_id               | game_name                                          |   effective_year |   ticket_price_local | currency_code   |   ticket_price_usd_nominal |   est_wage_minutes_to_buy |
|:-------|:----------------------|:---------------------------------------------------|-----------------:|---------------------:|:----------------|---------------------------:|--------------------------:|
| SE     | se_lotto              | Swedish Lotto 7/35                                 |             2025 |                 3    | SEK             |                     0.3055 |                      0.57 |
| NO     | no_lotto              | Norwegian Lotto 7/34                               |             2025 |                 5    | NOK             |                     0.481  |                      0.61 |
| LU     | lu_high_5             | Luxembourg High 5 (5/32)                           |             2025 |                 1    | EUR             |                     1.13   |                      0.92 |
| SG     | sg_toto               | Singapore Pools TOTO                               |             2025 |                 1    | SGD             |                     0.7648 |                      0.93 |
| AU     | au_saturday_lotto     | Saturday Lotto (TattsLotto / X Lotto / Gold Lotto) |             2025 |                 0.85 | AUD             |                     0.5477 |                      1.01 |
| FI     | fi_keno               | Finnish Keno 20/70 (Veikkaus)                      |             2025 |                 0.5  | EUR             |                     0.565  |                      1.2  |
| IS     | is_lotto              | Iceland Lottó (Íslensk Getspá)                     |             2025 |               150    | ISK             |                     1.1678 |                      1.43 |
| CA     | ca_ontario_daily_keno | Ontario Daily Keno                                 |             2025 |                 1    | CAD             |                     0.7153 |                      1.54 |
| CA     | ca_quebec_banco       | Québec Banco                                       |             2025 |                 1    | CAD             |                     0.7153 |                      1.54 |
| DK     | dk_lotto              | Danish Lotto 7/36                                  |             2025 |                 7    | DKK             |                     1.0571 |                      1.62 |

#### Highest-Priced Latest Entries (Top 10 — Note `cr_loteria_nacional` is a 10-Fraction *Entero*)

| iso2   | game_id                 | game_name                                          |   effective_year |   ticket_price_local | currency_code   |   ticket_price_usd_nominal |   est_wage_minutes_to_buy |
|:-------|:------------------------|:---------------------------------------------------|-----------------:|---------------------:|:----------------|---------------------------:|--------------------------:|
| CR     | cr_loteria_nacional     | Loteria Nacional & Gordo Navideno (Costa Rica)     |             2025 |              15000   | CRC             |                    29.7916 |                    179.02 |
| EC     | ec_loteria_nacional     | Loteria Nacional de Ecuador                        |             2025 |                 10   | USD             |                    10      |                    168.41 |
| ES     | es_el_gordo_navidad     | El Gordo de Navidad (Spanish Christmas Lottery)    |             2025 |                 20   | EUR             |                    22.5997 |                     70.1  |
| MZ     | mz_mega_jackpot         | Mozambique SOJOGO Mega Jackpot                     |             2025 |                 20   | MZN             |                     0.313  |                     56.86 |
| TH     | th_glo_lottery          | Thai Government Lottery (Salak Kin Baeng Rattaban) |             2025 |                 80   | THB             |                     2.4329 |                     36.24 |
| NL     | nl_staatsloterij        | Staatsloterij (Dutch State Lottery)                |             2025 |                 17.5 | EUR             |                    19.7747 |                     32.45 |
| AE     | ae_lucky_day            | The UAE Lottery — Lucky Day                        |             2025 |                 50   | AED             |                    13.6147 |                     30.61 |
| IN     | in_kerala_state_lottery | Kerala State Lottery (Weekly & Thiruvonam Bumper)  |             2025 |                 50   | INR             |                     0.5737 |                     25.78 |
| PT     | pt_lotaria_classica     | Lotaria Classica (Portuguese Classic Lottery)      |             2025 |                  5   | EUR             |                     5.6499 |                     22.18 |
| LB     | lb_loto_libanais        | Loto Libanais                                      |             2025 |             100000   | LBP             |                     1.1173 |                     21.27 |

### Steepest Real 2025-USD Price Increases vs. Deepest Real Price Declines (Multi-Decade Trajectories)

| iso2   | game_id            | game_name                                          | span      | first_local   | last_local   |   first_real_2025_usd |   last_real_2025_usd |   real_change_pct | first_wage_min   |   last_wage_min |
|:-------|:-------------------|:---------------------------------------------------|:----------|:--------------|:-------------|----------------------:|---------------------:|------------------:|:-----------------|----------------:|
| ES     | es_la_primitiva    | La Primitiva                                       | 1985–2025 | 25.0 ESP      | 1.0 EUR      |                  0.44 |                 1.13 |             156.8 | 3.8              |             3.5 |
| US     | us_mega_millions   | Mega Millions                                      | 1996–2025 | 1.0 USD       | 5.0 USD      |                  2.05 |                 5    |             143.6 | 4.0              |             6.7 |
| ES     | es_once_cupon      | ONCE Cupón (Cupón Diario, Cuponazo & Sueldazo)     | 1984–2025 | 50.0 ESP      | 2.0 EUR      |                  0.96 |                 2.26 |             134.5 | 8.3              |             7   |
| RU     | ru_russian_lotto   | Russian Lotto (90-Ball Bingo)                      | 1999–2025 | 10.0 RUB      | 150.0 RUB    |                  0.79 |                 1.79 |             128.4 | 36.6             |            12.3 |
| FR     | fr_loto            | FDJ Loto                                           | 1976–2025 | 1.0 FRF       | 2.2 EUR      |                  1.18 |                 2.49 |             111.1 | 3.7              |             6.1 |
| CH     | ch_swiss_lotto     | Swiss Lotto                                        | 1970–2025 | 1.0 CHF       | 2.5 CHF      |                  1.9  |                 3.01 |              58.6 | 6.7              |             3.1 |
| AU     | au_saturday_lotto  | Saturday Lotto (TattsLotto / X Lotto / Gold Lotto) | 1972–2025 | 0.25 AUD      | 0.85 AUD     |                  2.29 |                 0.55 |             -76.1 | 9.0              |             1   |
| MX     | mx_melate          | Melate                                             | 1993–2025 | 5.0 MXN       | 15.0 MXN     |                  3.58 |                 0.78 |             -78.2 | 31.8             |             6.7 |
| TH     | th_glo_lottery     | Thai Government Lottery (Salak Kin Baeng Rattaban) | 1974–2025 | 40.0 THB      | 80.0 THB     |                 12.82 |                 2.43 |             -81   | 686.9            |            36.2 |
| JP     | jp_nenmatsu_jumbo  | Nenmatsu Jumbo Takarakuji (Year-End Jumbo)         | 1945–2025 | 10.0 JPY      | 300.0 JPY    |                 11.93 |                 2    |             -83.2 | —                |             6.7 |
| SE     | se_lotto           | Swedish Lotto 7/35                                 | 1980–2025 | 2.0 SEK       | 3.0 SEK      |                  1.85 |                 0.31 |             -83.5 | 3.3              |             0.6 |
| NG     | ng_baba_ijebu_5_90 | Nigeria Premier Lotto (Baba Ijebu 5/90)            | 2015–2025 | 100.0 NGN     | 100.0 NGN    |                  0.71 |                 0.07 |             -90.7 | 24.1             |             6.5 |
| MY     | my_magnum_4d       | Magnum 4D                                          | 1968–2025 | 1.0 MYR       | 1.0 MYR      |                  3.02 |                 0.23 |             -92.3 | 114.5            |             2.1 |
| GH     | gh_national_weekly | Ghana National Weekly Lotto (5/90)                 | 2007–2025 | 1.0 GHS       | 1.0 GHS      |                  1.66 |                 0.08 |             -95.2 | 122.5            |             2.9 |

---

## 5. The Living Museum: 100 Curated Dossiers, 0 Natural Experiments & 343 Wikimedia Commons Metadata Records

- **Curated Story & Forensic Archive (`famous_cases_dossier.csv`):** **100 dossiers** across **29 jurisdictions** (**88/100 = 88.0%** contain DOI references), including **0** economic natural-experiment entries (**0/0** with DOI citations).
- **Archival Media Metadata Index (`archival_media_manifest.csv`):** **343 Wikimedia Commons metadata pointers (`1558–2026` across 89 jurisdictions)** — stored as attribution/license metadata only (zero third-party image bytes bundled; verify individual license/CC BY-SA terms before reuse).

### Dossier Breakdown by Category

| case_category                             |   n_cases |
|:------------------------------------------|----------:|
| economic_natural_experiments              |        26 |
| bizarre_coincidences_and_crowd_psychology |        19 |
| syndicate_and_math_arbitrage              |        15 |
| collective_windfalls_and_villages         |        13 |
| mechanical_bias_and_randomness            |        12 |
| proven_criminal_rigging                   |        10 |
| governance_or_procurement_corruption      |         2 |
| alleged_rigging_no_conviction             |         1 |
| broadcast_error_or_coincidence            |         1 |
| money_laundering_and_compliance           |         1 |

### Top 12 Highest Financial-Impact Entries in Dossier (Mixed Basis: Stocks, Turnover, Jackpots & Damages — See Notes)

|   year | iso2   | case_category                             | title                                                                                            | headline_stat                                                                                     | financial_impact_usd   |
|-------:|:-------|:------------------------------------------|:-------------------------------------------------------------------------------------------------|:--------------------------------------------------------------------------------------------------|:-----------------------|
|   1956 | GB     | economic_natural_experiments              | UK Premium Bonds (1956) & Prize-Linked Savings (PLS): The Global No-Loss Lottery Experiment      | £120B+ held by 22M+ savers; PLS empirically boosts savings & substitutes for lotteries            | $150.00B               |
|   2024 | GB     | economic_natural_experiments              | The UK National Lottery 30-Year Camelot→Allwyn Transition (2024): Anatomy of a Mega-Concession   | 1st operator change in 30 yrs (£50B+ Good Causes); £38B projected 10-yr commitment                | $48.00B                |
|   2015 | CN     | economic_natural_experiments              | China's April 2015 Blanket Online Lottery Ban: Halting an RMB 85B Digital Channel                | 8 ministries froze ~RMB 85B ($13.5B) online channel -> first historical sales decline (-3.8% YoY) | $13.50B                |
|   2005 | IT     | bizarre_coincidences_and_crowd_psychology | Italy's Venice Wheel #53 'Ritardatario' Mania: €3.5B+ Wagered on a 182-Draw Drought              | 182 draws missing on Ruota di Venezia → €3.5B–€4B bet; ended 2005-02-09 ([28,31,53,77,88])        | $4.50B                 |
|   2022 | US     | bizarre_coincidences_and_crowd_psychology | The $2.04 Billion World-Record Powerball Jackpot & the 69% Tax-and-Annuity Haircut               | $2.04B advertised → $997.6M cash → ~$628.5M net (69.2% haircut from headline!)                    | $2.04B                 |
|   2011 | ES     | collective_windfalls_and_villages         | Grañén, Huesca (2011): All 180 Series of El Gordo (€720M) Drop Onto One Rural County             | €720M (~$940M USD) single-town concentration on #58268 during peak Eurozone recession             | $940.0M                |
|   2025 | ES     | collective_windfalls_and_villages         | El Gordo 2025 (#79432) Showers Wildfire-Hit La Bañeza & Villablino (León) With Collective Relief | €400k/décimo across La Bañeza FC & León mining/rural towns devastated by 2025 fires               | $820.0M                |
|   2025 | INTL   | bizarre_coincidences_and_crowd_psychology | EuroMillions' Triple €250 Million Ceiling Year (2025): Austria, Ireland & France Hit the Max Cap | €250M cap won 3 times in 5 months (Mar 28 AT, Jun 17 IE, Aug 19 FR — all 100% tax-free!)          | $815.0M                |
|   2013 | ES     | economic_natural_experiments              | Spain's 2013 20% 'Gravamen Especial' Lottery Tax Shock (Ley 16/2012)                             | 20% withholding above €2,500 (2013) -> €40,000 (2020); ended 250 yrs tax-free prizes              | $550.0M                |
|   1930 | IE     | proven_criminal_rigging                   | The Irish Hospitals' Sweepstake (1930–1986): Global Contraband Empire, Counterfeits & Skimming   | 57 years; ~IR£140M+ to Irish hospitals amid massive promoter commissions & US smuggling           | $500.0M                |
|   2023 | IT     | collective_windfalls_and_villages         | Europe's All-Time Record €371.1M SuperEnalotto Won by a 90-Share Nationwide Syndicate            | €371.13M ($397M USD) split into 90 €5 shares (~€4.12M gross / €3.3M net each across Italy)        | $397.0M                |
|   1998 | US     | collective_windfalls_and_villages         | Ohio's 'Lucky 13' Machinists Win Record $295.7M Powerball — Birth of the American Office Pool    | 13 factory machinists pooled $130 → $295.7M world-record jackpot ($161.5M cash)                   | $295.7M                |
