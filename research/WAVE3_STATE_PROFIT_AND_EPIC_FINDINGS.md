# Lottery Atlas — Wave-3 State Profit, Game Profitability, Hardware Forensics & Epic Global Findings

Computed reproducibly from `data/db/lottery_atlas.duckdb` (**20 canonical tables**, **2,146,357 verified draws** across **385 games** and **78 jurisdictions**, **238,066 draws with verified `jackpot_winners`**, and **560 regime-segmented statistical tests**).

---

## 1. How Much Money Does the State Really Capture? (The Global "Double-Dip / Triple-Dip" Audit)

Our `state_fiscal_capture` table audits **52 sovereign nations/territories** (capturing **$103.17B/year** combined) plus **all 45 active US lottery states** (**$29.66B/year** = **2.01%** of all 50-state tax revenue, FY2024 US Census `GS00STATEFIN02` + `STC T00`), decomposing every country's take without double-counting into **Direct State Transfer + Operator Gaming Tax + Winner Tax Clawback**.

### Top 15 Sovereign Economies by Total Annual State Capture (USD)

| ISO2   | Country        |   FY | Total Capture   | Direct Transfer   | Operator Tax   | Winner Tax   | % of Sales   | % of Gov Tax   | Scope                 |
|:-------|:---------------|-----:|:----------------|:------------------|:---------------|:-------------|:-------------|:---------------|:----------------------|
| US     | United States  | 2024 | $29.66B         | $29.66B           | —              | —            | 28.33%       | 0.94%          | blended_casino_sports |
| CN     | China          | 2024 | $22.37B         | $22.37B           | —              | —            | 25.83%       | 1.70%          | pure_lottery          |
| FR     | France         | 2024 | $5.09B          | $216.5M           | $4.87B         | $0           | 20.70%       | 0.71%          | pure_lottery          |
| IT     | Italy          | 2024 | $4.97B          | $3.80B            | —              | $1.16B       | 20.24%       | 0.81%          | pure_lottery          |
| ES     | Spain          | 2024 | $3.95B          | $2.73B            | $878.9M        | $340.9M      | 27.61%       | 1.53%          | pure_lottery          |
| DE     | Germany        | 2025 | $3.73B          | $1.71B            | $2.02B         | $0           | 39.76%       | 0.68%          | pure_lottery          |
| GB     | United Kingdom | 2026 | $3.48B          | $2.22B            | $1.25B         | $0           | 33.28%       | 0.32%          | pure_lottery          |
| CA     | Canada         | 2025 | $3.39B          | $3.39B            | —              | $0           | 37.26%       | 1.07%          | blended_casino_sports |
| BR     | Brazil         | 2024 | $2.25B          | $1.90B            | —              | $345.3M      | 46.70%       | 0.67%          | pure_lottery          |
| SG     | Singapore      | 2025 | $2.18B          | $440.0M           | $1.74B         | $0           | 22.48%       | 2.67%          | blended_casino_sports |
| KR     | South Korea    | 2025 | $2.18B          | $2.18B            | —              | —            | 40.56%       | 0.88%          | pure_lottery          |
| VN     | Vietnam        | 2024 | $1.96B          | $1.96B            | —              | —            | 32.21%       | 2.85%          | pure_lottery          |
| JP     | Japan          | 2024 | $1.82B          | $1.82B            | —              | $0           | 36.19%       | 0.37%          | pure_lottery          |
| TH     | Thailand       | 2025 | $1.54B          | $1.54B            | —              | —            | 30.17%       | 1.75%          | pure_lottery          |
| AU     | Australia      | 2025 | $1.34B          | $245.0M           | $1.10B         | $0           | 20.13%       | 0.32%          | pure_lottery          |

### Steepest Pure-Lottery Fiscal Extraction (% of Gross Sales, Excl. GGR-Only Reporters)

| ISO2   | Country                      |   FY | Gross Sales   | Total Capture   | Capture % Sales   | Primary Earmark       | Scope                 |
|:-------|:-----------------------------|-----:|:--------------|:----------------|:------------------|:----------------------|:----------------------|
| BR     | Brazil                       | 2024 | $4.81B        | $2.25B          | 46.70%            | health_social_welfare | pure_lottery          |
| KR     | South Korea                  | 2025 | $5.38B        | $2.18B          | 40.56%            | health_social_welfare | pure_lottery          |
| HK     | Hong Kong                    | 2026 | $1.21B        | $482.1M         | 40.00%            | health_social_welfare | pure_lottery          |
| DE     | Germany                      | 2025 | $9.38B        | $3.73B          | 39.76%            | mixed_good_causes     | pure_lottery          |
| CL     | Chile                        | 2023 | $182.8M       | $71.8M          | 39.29%            | mixed_good_causes     | pure_lottery          |
| CA     | Canada                       | 2025 | $9.09B        | $3.39B          | 37.26%            | general_treasury      | blended_casino_sports |
| JP     | Japan                        | 2024 | $5.02B        | $1.82B          | 36.19%            | local_municipal_works | pure_lottery          |
| IN     | India (Kerala State Lottery) | 2025 | $1.58B        | $550.5M         | 34.75%            | health_social_welfare | pure_lottery          |
| PH     | Philippines                  | 2025 | $1.13B        | $387.8M         | 34.26%            | health_social_welfare | pure_lottery          |
| GB     | United Kingdom               | 2026 | $10.45B       | $3.48B          | 33.28%            | mixed_good_causes     | pure_lottery          |
| VN     | Vietnam                      | 2024 | $6.07B        | $1.96B          | 32.21%            | local_municipal_works | pure_lottery          |
| TH     | Thailand                     | 2025 | $5.09B        | $1.54B          | 30.17%            | general_treasury      | pure_lottery          |

*(Among `ggr_only_basis` economies, states capture **67.51%** of GGR in Switzerland, **61.76%** in Finland, **61.03%** in Denmark, **50.00%** in Austria, **43.45%** in Luxembourg, **39.38%** in Greece, and **36.36%** in Czechia.)*

### Most Lottery-Dependent Budgets on Earth (% of Total Government Tax Revenue)

#### Sovereign Nations (Top 12)

| ISO2   | Country     |   FY | State Capture   | % of Gov Tax   | Earmark               | Scope                 |
|:-------|:------------|-----:|:----------------|:---------------|:----------------------|:----------------------|
| VN     | Vietnam     | 2024 | $1.96B          | 2.85%          | local_municipal_works | pure_lottery          |
| SG     | Singapore   | 2025 | $2.18B          | 2.67%          | mixed_good_causes     | blended_casino_sports |
| TH     | Thailand    | 2025 | $1.54B          | 1.75%          | general_treasury      | pure_lottery          |
| CN     | China       | 2024 | $22.37B         | 1.70%          | health_social_welfare | pure_lottery          |
| ES     | Spain       | 2024 | $3.95B          | 1.53%          | general_treasury      | pure_lottery          |
| PA     | Panama      | 2024 | $89.7M          | 1.44%          | health_social_welfare | pure_lottery          |
| GR     | Greece      | 2024 | $978.6M         | 1.39%          | general_treasury      | ggr_only_basis        |
| PT     | Portugal    | 2024 | $969.5M         | 1.38%          | health_social_welfare | pure_lottery          |
| CA     | Canada      | 2025 | $3.39B          | 1.07%          | general_treasury      | blended_casino_sports |
| TW     | Taiwan      | 2024 | $1.11B          | 0.98%          | health_social_welfare | pure_lottery          |
| CH     | Switzerland | 2025 | $979.1M         | 0.98%          | mixed_good_causes     | ggr_only_basis        |
| HU     | Hungary     | 2024 | $486.7M         | 0.96%          | general_treasury      | blended_casino_sports |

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

### Verified "Double-Dip / Triple-Dip" Winner-Tax Clawbacks & Institutional Earmark Divide

- **Spain's Triple-Dip (`$3.95B / €3.65B` in 2024, `1.53%` of central tax):** SELAE €2,275M dividend + €812M corporate income tax (`Impuesto sobre Sociedades`) + AEAT **€315M** (`ACTUAL_REPORTED` 2024; €327M in 2025) from the 20% *Gravamen Especial* above €40k + €250M ONCE statutory disability mandate.
- **Brazil's 46.70% Squeeze (`$2.25B / R$12.10B`):** Players keep only 34.0% in net prizes while the State takes R$10.24B in Law 13,756 social transfers + **R$1.86B ($345.3M)** in 30% IRRF winner tax.
- **Italy's €1.08B *Tassa sulla Fortuna* (`$4.97B` total):** ADM Libro Blu 2024 confirms €3,515M direct lottery *Erario* + **€1,075.4M ($1.16B)** `Imposta DL 50/2017` withholding on winnings.
- **Colombia's Live Open-Data Ledger (`usa4-yg4a`, 8,628 rows):** 17% *Impuesto a Ganadores* (`$14.38M`) supplies **22.7%** of all departmental lottery transfers to public health.
- **Structural Earmark Divide:** **23 of 45 US lottery states (51%)** earmark proceeds to **Education** (with Pennsylvania as the sole 100% senior-citizens state), whereas sovereign nations overwhelmingly route funds to **General Treasury** and **Health & Social Welfare**.

| primary_beneficiary_earmark   |   sovereign_nations |   us_states |
|:------------------------------|--------------------:|------------:|
| general_treasury              |                  17 |           8 |
| health_social_welfare         |                  13 |           1 |
| mixed_good_causes             |                  11 |           9 |
| sports_culture_heritage       |                   7 |           1 |
| local_municipal_works         |                   3 |           3 |
| education                     |                   1 |          23 |

---

## 2. Which Lottery Games & Product Categories Are Most Profitable for the State?

Auditing **162 game & product-category lines across 28 countries and 43 canonical operators** (73 distinct canonical `game_id`s) reveals a striking **Global Margin-vs.-Volume Paradox**:

- **Draw Lotto (`draw_lotto`)** yields **2.0× more direct state profit (`$27.90B`)** than **Instant Scratch-Offs (`$13.89B`)** on virtually identical audited turnover (`$76.44B` vs. `$74.40B`), and **2.1× more profit** than **Sports Betting (`$13.14B`)** on 26% less turnover (`$102.76B`).
- **Daily Digits (`Pick 3 / Pick 4 / Win 4 / Numbers`)** lead median net state profit margin at **40.20%** (peaking at **50.48%** audited Aid to Education across New York's 5 core draw/digits games).
- **Digital e-Instants compress margins toward casino slots:** Georgia's 3-way audited breakdown shows **Draw Games (52.5% RTP)** → **Paper Scratchers (66.2% RTP)** → **Diggi e-Instants (79.1% RTP, ~11.9% state margin)**.

### Global Product-Category Profitability Hierarchy (Excl. Portfolio Aggregates)

| product_category   |   n_rows |   n_countries |   median_rtp_pct |   median_ggr_pct |   median_net_margin_pct |   median_post_tax_take_pct |   audited_sales_usd_B |   direct_state_profit_usd_B |
|:-------------------|---------:|--------------:|-----------------:|-----------------:|------------------------:|---------------------------:|----------------------:|----------------------------:|
| daily_digits       |       14 |             5 |             50   |             50   |                   40.2  |                      41.43 |                  4.77 |                        2.08 |
| draw_lotto         |       68 |            25 |             50   |             50   |                   37.52 |                      39.95 |                 76.44 |                       27.9  |
| annuity_and_addon  |        8 |             5 |             53.5 |             46.5 |                   36.93 |                      40.08 |                  3.28 |                        1.28 |
| keno_monitor       |        7 |             5 |             65   |             35   |                   26.66 |                      27.06 |                  7.81 |                        2.41 |
| passive_raffle     |       12 |             7 |             65   |             35   |                   23.95 |                      25.92 |                 15.62 |                        4.19 |
| instant_scratch    |       30 |            19 |             65   |             35   |                   21.4  |                      21.4  |                 74.4  |                       13.89 |
| sports_betting     |       16 |            13 |             80   |             20   |                   12.29 |                      12.29 |                102.76 |                       13.14 |

### Top 15 Individual Named Flagship Games by Direct Annual State Profit (USD)

| ISO2   | Game                                                                            | Category       | Sales   | RTP    | Pre-Tax Margin   | Post-Tax Take   | Direct State Profit   |
|:-------|:--------------------------------------------------------------------------------|:---------------|:--------|:-------|:-----------------|:----------------|:----------------------|
| CN     | China Lotto & Digital Games (Double Color Ball SSQ, Super Lotto DLT, 3D, PL3/5) | draw_lotto     | $24.85B | 51.00% | 36.00%           | 38.50%          | $8.95B                |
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
| JP     | Takarakuji Loto 6                                                               | draw_lotto     | $1.46B  | 45.00% | 37.64%           | 37.64%          | $550.3M               |
| BR     | CAIXA Lotofácil                                                                 | draw_lotto     | $1.37B  | 43.35% | 37.52%           | 46.96%          | $515.2M               |
| JP     | Nenmatsu Jumbo Takarakuji (Year-End Jumbo)                                      | passive_raffle | $1.34B  | 46.50% | 36.14%           | 36.14%          | $485.4M               |
| US     | New York Win 4                                                                  | daily_digits   | $947.6M | —      | 50.48%           | 50.98%          | $478.4M               |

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

### Intra-Country Profitability Spreads (Highest-Margin vs. Lowest-Margin Product Inside the Same Monopoly)

| iso2   |   n_products | highest_margin_game                                                                          |   high_margin_pct | lowest_margin_game                                                                 |   low_margin_pct |   spread_pp |
|:-------|-------------:|:---------------------------------------------------------------------------------------------|------------------:|:-----------------------------------------------------------------------------------|-----------------:|------------:|
| US     |           43 | New York Pick 10 (daily_digits)                                                              |             50.48 | Georgia Diggi Games (Online e-Instants) (instant_scratch)                          |            11.87 |       38.61 |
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

## 3. Draw Hardware vs. Empirical Randomness: Physical Air-Mix vs. Gravity Drums vs. Certified Digital RNG

Linking our **152-game Hardware & RNG Registry** (`draw_hardware_and_rng.csv`, incl. UK NS&I ERNIE 5 optical quantum QRNG) to `draw_statistics` covers **274 regime-segmented tests across 148 games (929,677 historical draws)**.

### Empirical Uniformity by Draw Mechanism Type (All Matched Regimes)

| draw_mechanism_type         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   mean_reduced_chi2 |   pct_nominal_p05 |   n_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|--------------------:|------------------:|----------------:|---------------:|
| wooden_boxwood_brass_drum   |           3 |         3 |           371 |                1.4444 |              1.6553 |             33.33 |               1 |              0 |
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |              1.0564 |             25    |               1 |              0 |
| pneumatic_air_mix           |         135 |        77 |        539019 |                1.0429 |              1.1154 |             17.04 |              23 |              4 |
| hybrid_physical_to_rng      |          22 |         9 |         75225 |                1.0005 |              1.2798 |              9.09 |               2 |              2 |
| gravity_pick_drum           |          96 |        45 |        144696 |                0.9905 |              1.0698 |              8.33 |               8 |              1 |
| digital_rng                 |          14 |        12 |         61613 |                0.9785 |              1.0342 |              0    |               0 |              0 |

### Era-Resolved Uniformity (Splitting Hybrid Games into Pre-RNG Physical vs. Post-RNG Digital Regimes)

| effective_mechanism         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   pct_nominal_p05 |   n_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|------------------:|----------------:|---------------:|
| wooden_boxwood_brass_drum   |           3 |         3 |           371 |                1.4444 |             33.33 |               1 |              0 |
| hybrid_spans_transition     |           8 |         8 |         51451 |                1.1843 |             25    |               2 |              2 |
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |             25    |               1 |              0 |
| pneumatic_air_mix           |         135 |        77 |        539019 |                1.0429 |             17.04 |              23 |              4 |
| gravity_pick_drum           |          96 |        45 |        144696 |                0.9905 |              8.33 |               8 |              1 |
| digital_rng                 |          14 |        12 |         61613 |                0.9785 |              0    |               0 |              0 |
| hybrid_mixed_span           |           1 |         1 |         14985 |                1.1976 |              0    |               0 |              0 |
| hybrid_post_rng_digital     |           8 |         6 |          4412 |                0.8052 |              0    |               0 |              0 |
| hybrid_pre_rng_physical     |           5 |         2 |          4377 |                0.9912 |              0    |               0 |              0 |

### Formal Non-Parametric Tests Across Hardware Classes

- **Pneumatic Air-Mix (`n=135`, `17.04%` nominal $p<0.05$) vs. Gravity-Pick Drum (`n=96`, `8.33%` nominal $p<0.05$):** One-sided Mann-Whitney $p = 0.08668$ on reduced $\chi^2/\text{df}$; Fisher exact $p = 0.04085$ on nominal $p<0.05$ rate.
- **Pneumatic Air-Mix (`n=135`, `17.04%` nominal $p<0.05$) vs. Certified Digital RNG (`n=22`, `0.0%` nominal $p<0.05$):** One-sided Mann-Whitney $p = 0.07299$ on reduced $\chi^2/\text{df}$; Fisher exact $p = 0.02315$.

### Uniformity by Hardware Manufacturer / Vendor Class

| vendor_group            |   n_regimes |   n_games |   median_reduced_chi2 |   pct_nominal_p05 |   n_fdr_reject |
|:------------------------|------------:|----------:|----------------------:|------------------:|---------------:|
| Smartplay International |         130 |        64 |                0.9885 |              7.69 |              1 |
| Undisclosed / Other     |          64 |        34 |                1.0213 |             15.62 |              2 |
| Other Verified Vendor   |          31 |        28 |                1.1098 |             22.58 |              3 |
| Ryo Catteau             |          27 |        11 |                1.0571 |              7.41 |              0 |
| Akanis / WinTV / Editec |          18 |         7 |                1.0707 |             27.78 |              1 |
| SELAE Artisanal Brass   |           2 |         2 |                1.7607 |             50    |              0 |
| Szrek2Solutions (RNG)   |           2 |         2 |                1.1442 |              0    |              0 |

### Wave-3 Independent Forensic Audit Verdicts (Full Details: [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md))

1. **China `cn_dlt` (`2007–2013`):** First published by Mingjie Zhang (`lottery.fateaudit.com`, Oct 2026, `doi:10.5281/zenodo.23553949`); our dual-source `962/962` audit pinpoints Draw `13100` (`2013-08-28`) and Rack 5 (`29–35`, $z=+14.13$); clean for 13 years since (`p=0.927`).
2. **Lithuania `lt_jega` (`2006–2018`, peak `2006–2009`) — `CONFIRMED_DUAL_SOURCE`:** `1,252/1,252` exact match vs. `loterijos.net`. 13-year 4-column loading-rack / incomplete-mixing stratification: Main-6 & Bonus-1 from the same 30-ball drum are anti-correlated (`r = -0.840`, $p = 2.73 \times 10^{-35}$).
3. **Latvia `lv_keno` (`2011–2016`) — `CONFIRMED_DUAL_SOURCE`:** Verified `400/400` balls against official `latloto.lv` ($p = 1.78 \times 10^{-58}$ after dropping 1 mirror copy-paste duplicate). 10-ball block depletion (`11–20` $-8.53\sigma$, `31–40` $-6.64\sigma$) across Morning/Day/Evening until the 2017 machine overhaul.
4. **Ivory Coast LONACI `ci_loto_bonheur_5_90` Digital (`2023–2026`) — `CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`:** Official `lotobonheur.ci` API with 3 clean uniform controls (`p > 0.26`). Digital `2023-Q2..Nov 2026` rejects at $p = 3.76 \times 10^{-53}$ (`r(WIN,MACH) = +0.549`, all 8 repdigits `11..88` in top 19/90); warrants independent cryptographic RNG audit.
5. **Australia Lotterywest `au_super_66` (`1990–2004`) — `CONFIRMED_DUAL_SOURCE`:** Official CSV corroborated by NLA Trove (*The Canberra Times*). Identical-batch 6-barrel digit bias ($p = 5.05 \times 10^{-11}$, all 15/15 barrel pairs positively correlated $\bar{r}=+0.401$), resolved cleanly since 2006 (`p=0.208`).
6. **Newly Flagged Wave-3 Planetary Census Signals (from the +952k Wave-3 Draw Expansion):**
   - **Canada Ontario `ca_ontario_daily_keno` (`2020-Q2..2024-Q4`, overall $p = 1.62 \times 10^{-40}$):** Spot-verified 80/80 balls exact against `totimes.ca` (2021-06-01) and `newswire.ca` (2023-03-15). Uniform `2015–2019` ($p=0.03..0.11$), then exhibits a sharp 5-year 10-ball block structure + extreme depletion at `#33` (`875` vs. `1,041` expected) with Midday vs. Evening correlating at $r = +0.8268$ ($p = 1.19 \times 10^{-18}$), before abruptly returning to textbook uniformity in `2025–2026` (`p = 0.667, 0.720`). Flagged for full-series official OLG / AGCO hardware-transition audit.
   - **Germany Official WestLotto `de_spiel_77` (`1999–2006`, $n=735$, $p = 1.23 \times 10^{-9}$):** Direct official WestLotto archive with triple clean controls (`1975–1998` $p>0.40$, `2015–2022` $p=0.522$, and sister game `de_super_6` on the exact same 735 dates $p=0.402$). All **7/7 separate digit tubes** simultaneously undershoot on both digit `2` (`401` vs. `514.5`) and digit `9` (`416` vs. `514.5`, `14/14` negative tube signs, binomial $p = 6.1 \times 10^{-5}$), paralleling `au_super_66`'s multi-barrel batch-mass signature.
   - **Canada `ca_quebec_banco` ($p = 7.5 \times 10^{-8}$, 1994–2013 physical era vs. textbook-uniform 2014–2026 `p > 0.47`) & Ukraine `ua_keno` ($p = 3.5 \times 10^{-8}$, single mirror source flagged pending official UNL verification).**

---

## 4. Participation, Digital Leapfrogging, Peer-Reviewed Regressivity & The 314× Ticket Affordability Divide

Across **67 countries** in `participation_and_demographics.csv` and **242 historical price milestones across 61 flagship games (1812–2026)** in `ticket_price_history.csv`:

- **Extreme Digital Channel Divide (`0%` to `81%`):** Online sales share correlates positively with PPP GDP/capita (Spearman $\rho = 0.266$, $p = 0.20977$, $n = 24$), led by **Norway (`81%`, eliminating all retail terminals by Jan 1, 2028)**, **South Africa (`65%` mobile banking leapfrog)**, **Finland (`60%`)**, **Sweden (`59%`)**, and **UK (`51%`)**, contrasting with **Spain (`3%`)**, **South Korea (`5%` statutory cap)**, and **China/India/Malaysia/Taiwan (`0%` online ban)**.
- **Universal Regressivity (8 Peer-Reviewed Suits Indices — ALL Strictly Negative):** Every single published national Suits index is negative (regressive), ranging from **Israel (`-0.420`)** and **United States (`-0.310`)** through **Ireland (`-0.270`)**, **Germany (`-0.230`)**, **Japan (`-0.203`)**, **Switzerland (`-0.184`)**, **Australia (`-0.112`)**, and **Canada (`-0.100`)**.

### Top 12 Online/Digital Channel Leaders & Physical Holdouts

| iso2   | country_name_en   |   online_digital_sales_share_pct |   adult_participation_annual_pct |   retail_pos_per_100k_adults |
|:-------|:------------------|---------------------------------:|---------------------------------:|-----------------------------:|
| NO     | Norway            |                             81   |                             61.8 |                        58.68 |
| ZA     | South Africa      |                             65   |                             65.7 |                        18.71 |
| FI     | Finland           |                             60   |                             70   |                       nan    |
| SE     | Sweden            |                             59   |                             56   |                        57.37 |
| GB     | United Kingdom    |                             51   |                             44   |                        75.38 |
| DK     | Denmark           |                             50   |                            nan   |                        72.92 |
| EE     | Estonia           |                             50   |                            nan   |                       nan    |
| NZ     | New Zealand       |                             46   |                             55.2 |                        25.16 |
| AU     | Australia         |                             40.9 |                             46.8 |                        19.12 |
| CZ     | Czechia           |                             39.5 |                            nan   |                        82.02 |
| HU     | Hungary           |                             33   |                            nan   |                        52.77 |
| GR     | Greece            |                             32   |                            nan   |                        36.52 |
| JP     | Japan             |                             30   |                             47.5 |                       nan    |
| BE     | Belgium           |                             27   |                            nan   |                        66.95 |
| DE     | Germany           |                             24   |                             30   |                        29.2  |
| TH     | Thailand          |                             24   |                             45.4 |                       326.28 |
| CH     | Switzerland       |                             23   |                             39.4 |                       103.42 |
| IE     | Ireland           |                             18.1 |                             49   |                        95.88 |
| FR     | France            |                             14   |                             34.2 |                        50.17 |
| KR     | South Korea       |                              5   |                             56.5 |                        20.53 |
| ES     | Spain             |                              3   |                             64.9 |                        25.27 |
| IN     | India             |                              0   |                            nan   |                        13.52 |
| MY     | Malaysia          |                              0   |                            nan   |                         5.3  |
| CN     | China             |                              0   |                            nan   |                        16.81 |
| TW     | Taiwan            |                              0   |                            nan   |                       nan    |

### Peer-Reviewed National Suits Regressivity Indices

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

### 2025/2026 Global Wage-Minutes Affordability Extremes (314× Spread)

#### Most Affordable Flagship Tickets Globally (Minutes of Work)

| iso2   | game_id            | game_name                                          |   effective_year |   ticket_price_local | currency_code   |   ticket_price_usd_nominal |   est_wage_minutes_to_buy |
|:-------|:-------------------|:---------------------------------------------------|-----------------:|---------------------:|:----------------|---------------------------:|--------------------------:|
| SE     | se_lotto           | Swedish Lotto 7/35                                 |             2025 |                3     | SEK             |                     0.3055 |                      0.57 |
| NO     | no_lotto           | Norwegian Lotto 7/34                               |             2025 |                5     | NOK             |                     0.481  |                      0.61 |
| SG     | sg_toto            | Singapore Pools TOTO                               |             2025 |                1     | SGD             |                     0.7648 |                      0.93 |
| AU     | au_saturday_lotto  | Saturday Lotto (TattsLotto / X Lotto / Gold Lotto) |             2025 |                0.85  | AUD             |                     0.5477 |                      1.01 |
| DK     | dk_lotto           | Danish Lotto 7/36                                  |             2025 |                7     | DKK             |                     1.0571 |                      1.62 |
| IL     | il_lotto           | Israel Lotto (Mifal HaPayis)                       |             2025 |                3     | ILS             |                     0.8691 |                      1.71 |
| AU     | au_oz_lotto        | Oz Lotto                                           |             2025 |                1.5   | AUD             |                     0.9665 |                      1.77 |
| AU     | au_powerball       | Powerball Australia                                |             2025 |                1.575 | AUD             |                     1.0148 |                      1.86 |
| NZ     | nz_lotto_powerball | Lotto NZ & Powerball                               |             2025 |                1.5   | NZD             |                     0.872  |                      2.11 |
| MY     | my_magnum_4d       | Magnum 4D                                          |             2025 |                1     | MYR             |                     0.2334 |                      2.13 |

#### Most Expensive Flagship Tickets Globally (Minutes of Work)

| iso2   | game_id                 | game_name                                          |   effective_year |   ticket_price_local | currency_code   |   ticket_price_usd_nominal |   est_wage_minutes_to_buy |
|:-------|:------------------------|:---------------------------------------------------|-----------------:|---------------------:|:----------------|---------------------------:|--------------------------:|
| CR     | cr_loteria_nacional     | Loteria Nacional & Gordo Navideno (Costa Rica)     |             2025 |              15000   | CRC             |                    29.7916 |                    179.02 |
| ES     | es_el_gordo_navidad     | El Gordo de Navidad (Spanish Christmas Lottery)    |             2025 |                 20   | EUR             |                    22.5997 |                     70.1  |
| TH     | th_glo_lottery          | Thai Government Lottery (Salak Kin Baeng Rattaban) |             2025 |                 80   | THB             |                     2.4329 |                     36.24 |
| NL     | nl_staatsloterij        | Staatsloterij (Dutch State Lottery)                |             2025 |                 17.5 | EUR             |                    19.7747 |                     32.45 |
| AE     | ae_lucky_day            | The UAE Lottery — Lucky Day                        |             2025 |                 50   | AED             |                    13.6147 |                     30.61 |
| IN     | in_kerala_state_lottery | Kerala State Lottery (Weekly & Thiruvonam Bumper)  |             2025 |                 50   | INR             |                     0.5737 |                     25.78 |
| PT     | pt_lotaria_classica     | Lotaria Classica (Portuguese Classic Lottery)      |             2025 |                  5   | EUR             |                     5.6499 |                     22.18 |
| CO     | co_baloto               | Baloto                                             |             2025 |               5700   | COP             |                     1.4063 |                     19.72 |
| PE     | pe_la_tinka             | La Tinka                                           |             2025 |                  5   | PEN             |                     1.4017 |                     17.37 |
| AR     | ar_quini_6              | Quini 6                                            |             2025 |               2000   | ARS             |                     1.6118 |                     12.94 |

### Steepest Real 2025-USD Price Increases vs. Deepest Real Price Declines (Multi-Decade Trajectories)

| iso2   | game_id            | game_name                                          | span      | first_local   | last_local   |   first_real_2025_usd |   last_real_2025_usd |   real_change_pct |   first_wage_min |   last_wage_min |
|:-------|:-------------------|:---------------------------------------------------|:----------|:--------------|:-------------|----------------------:|---------------------:|------------------:|-----------------:|----------------:|
| ES     | es_la_primitiva    | La Primitiva                                       | 1985–2025 | 25.0 ESP      | 1.0 EUR      |                  0.44 |                 1.13 |             156.8 |              3.8 |             3.5 |
| US     | us_mega_millions   | Mega Millions                                      | 1996–2025 | 1.0 USD       | 5.0 USD      |                  2.05 |                 5    |             143.6 |              4   |             6.7 |
| ES     | es_once_cupon      | ONCE Cupón (Cupón Diario, Cuponazo & Sueldazo)     | 1984–2025 | 50.0 ESP      | 2.0 EUR      |                  0.96 |                 2.26 |             134.5 |              8.3 |             7   |
| RU     | ru_russian_lotto   | Russian Lotto (90-Ball Bingo)                      | 1999–2025 | 10.0 RUB      | 150.0 RUB    |                  0.79 |                 1.79 |             128.4 |             36.6 |            12.3 |
| FR     | fr_loto            | FDJ Loto                                           | 1976–2025 | 1.0 FRF       | 2.2 EUR      |                  1.18 |                 2.49 |             111.1 |              3.7 |             6.1 |
| CH     | ch_swiss_lotto     | Swiss Lotto                                        | 1970–2025 | 1.0 CHF       | 2.5 CHF      |                  1.9  |                 3.01 |              58.6 |              6.7 |             3.1 |
| KR     | kr_lotto_645       | Lotto 6/45                                         | 2002–2025 | 2000.0 KRW    | 1000.0 KRW   |                  2.86 |                 0.7  |             -75.4 |             14.1 |             2.3 |
| AU     | au_saturday_lotto  | Saturday Lotto (TattsLotto / X Lotto / Gold Lotto) | 1972–2025 | 0.25 AUD      | 0.85 AUD     |                  2.29 |                 0.55 |             -76.1 |              9   |             1   |
| MX     | mx_melate          | Melate                                             | 1993–2025 | 5.0 MXN       | 15.0 MXN     |                  3.58 |                 0.78 |             -78.2 |             31.8 |             6.7 |
| TH     | th_glo_lottery     | Thai Government Lottery (Salak Kin Baeng Rattaban) | 1974–2025 | 40.0 THB      | 80.0 THB     |                 12.82 |                 2.43 |             -81   |            686.9 |            36.2 |
| JP     | jp_nenmatsu_jumbo  | Nenmatsu Jumbo Takarakuji (Year-End Jumbo)         | 1945–2025 | 10.0 JPY      | 300.0 JPY    |                 11.93 |                 2    |             -83.2 |            nan   |             6.7 |
| SE     | se_lotto           | Swedish Lotto 7/35                                 | 1980–2025 | 2.0 SEK       | 3.0 SEK      |                  1.85 |                 0.31 |             -83.5 |              3.3 |             0.6 |
| MY     | my_magnum_4d       | Magnum 4D                                          | 1968–2025 | 1.0 MYR       | 1.0 MYR      |                  3.02 |                 0.23 |             -92.3 |            114.5 |             2.1 |
| GH     | gh_national_weekly | Ghana National Weekly Lotto (5/90)                 | 2007–2025 | 1.0 GHS       | 1.0 GHS      |                  1.66 |                 0.08 |             -95.2 |            122.5 |             2.9 |

---

## 5. The Living Museum: 76 Verified Dossiers, 15 DOI-Verified Natural Experiments & 201 Open Archival Images

- **Curated Story & Forensic Archive (`famous_cases_dossier.csv`):** **76 verified dossiers** across **27 jurisdictions** (**70/76 = 92.1%** backed by verified academic DOIs), including **15/15** landmark economic natural experiments (Imbens–Rubin–Sacerdote 2001, Cesarini/Östling/Lindqvist Swedish wealth-shock papers, Kuhn Dutch Postcode Lottery social spillovers, etc.).
- **Open Archival Media (`archival_media_manifest.csv`):** **201 open-license Wikimedia Commons images (`1593–2026`)**, ready for direct editorial embedding in Phase 2.

### Dossier Breakdown by Category

| case_category                             |   n_cases |
|:------------------------------------------|----------:|
| economic_natural_experiments              |        15 |
| bizarre_coincidences_and_crowd_psychology |        15 |
| syndicate_and_math_arbitrage              |        13 |
| proven_criminal_rigging                   |        13 |
| mechanical_bias_and_randomness            |        10 |
| collective_windfalls_and_villages         |        10 |

### Top 12 Highest Financial-Impact Cases & Scandals in Lottery History

|   year | iso2   | case_category                             | title                                                                                                | headline_stat                                                                                             | financial_impact_usd   |
|-------:|:-------|:------------------------------------------|:-----------------------------------------------------------------------------------------------------|:----------------------------------------------------------------------------------------------------------|:-----------------------|
|   2005 | IT     | bizarre_coincidences_and_crowd_psychology | Italy's Venice Wheel #53 'Ritardatario' Mania: €3.5B+ Wagered on a 182-Draw Drought                  | 182 draws missing on Ruota di Venezia → €3.5B–€4B bet; ended 2005-02-09 ([28,31,53,77,88])                | $4.50B                 |
|   2022 | US     | bizarre_coincidences_and_crowd_psychology | The $2.04 Billion World-Record Powerball Jackpot & the 69% Tax-and-Annuity Haircut                   | $2.04B advertised → $997.6M cash → ~$628.5M net (69.2% haircut from headline!)                            | $2.04B                 |
|   2011 | ES     | collective_windfalls_and_villages         | Grañén, Huesca (2011): All 180 Series of El Gordo (€720M) Drop Onto One Rural County                 | €720M (~$940M USD) single-town concentration on #58268 during peak Eurozone recession                     | $940.0M                |
|   2025 | ES     | collective_windfalls_and_villages         | El Gordo 2025 (#79432) Showers Wildfire-Hit La Bañeza & Villablino (León) With Collective Relief     | €400k/décimo across La Bañeza FC & León mining/rural towns devastated by 2025 fires                       | $820.0M                |
|   2025 | INTL   | bizarre_coincidences_and_crowd_psychology | EuroMillions' Triple €250 Million Ceiling Year (2025): Austria, Ireland & France Hit the Max Cap     | €250M cap won 3 times in 5 months (Mar 28 AT, Jun 17 IE, Aug 19 FR — all 100% tax-free!)                  | $815.0M                |
|   2023 | IT     | collective_windfalls_and_villages         | Europe's All-Time Record €371.1M SuperEnalotto Won by a 90-Share Nationwide Syndicate                | €371.13M ($397M USD) split into 90 €5 shares (~€4.12M gross / €3.3M net each across Italy)                | $397.0M                |
|   1998 | US     | collective_windfalls_and_villages         | Ohio's 'Lucky 13' Machinists Win Record $295.7M Powerball — Birth of the American Office Pool        | 13 factory machinists pooled $130 → $295.7M world-record jackpot ($161.5M cash)                           | $295.7M                |
|   2016 | SE     | economic_natural_experiments              | The Swedish Lottery Wealth-Shock Panel: Life Satisfaction, Child Health, Labor & Pocketbook Politics | $277M+ prizes linked to registries: 5–22 yr happiness gains, ~1.1%/$100k labor drop, rightward vote shift | $277.0M                |
|   2010 | IT     | collective_windfalls_and_villages         | SuperEnalotto's 70-Share Nationwide Syndicate Breaks a 9-Month Drought for €177.7M                   | 70 Italian buyers split €177.7M (€2.54M each) via Sisal's national *bacheca* system                       | $247.0M                |
|   2026 | BR     | collective_windfalls_and_villages         | Brazil's Mega da Virada Crosses R$1.091 Billion Powered by Neighborhood 'Bolões'                     | R$1.091B (~$198.4M USD, Concurso 2955) — South America's first billion-real jackpot                       | $198.4M                |
|   2007 | CA     | proven_criminal_rigging                   | Ontario OLG Retailer Ticket-Theft Scandal: Statistical Forensics Catch Clerks Stealing Jackpots      | CAD $198M+ won by Ontario retailers (1999–2006) — statistically impossible insider win rate               | $175.0M                |
|   2011 | ES     | collective_windfalls_and_villages         | Sodeto, Spain (2011): Every Household in the Village Won El Gordo — Except One Greek Filmmaker       | ~70 of 71 village households won €120M+ on #58268; sole non-winner filmed the documentary                 | $156.0M                |
