# Lotteries of the World — Econometric, Governance, Unclaimed Economy & Hardware Synthesis

Computed reproducibly from `lottery_atlas.duckdb` (**24 canonical source tables**, **3,617,666 draw records** [`3,580,559` primary non-duplicate draws] across **598 games** and **120 jurisdictions**, **358,918 draws with verified `jackpot_winners`** across **45 jurisdictions**, **828 regime-segmented statistical tests** [`13` main BH-FDR rejections], **92 clean disjoint Lottery Gini games**, **82 sovereign nations + 45 US states** in state fiscal capture, **225 game profitability lines**, **262 hardware-mapped games** across **78 jurisdictions**, **100 museum dossiers**, **193 geolocated civic monuments**, and **343 Wikimedia Commons metadata pointers**).

---

## 1. Are National Lotteries Recession-Proof? (Longitudinal Macro-Shock Panel)

Using `macro_shock_longitudinal_panel` (**594 audited country-years across 44 economies, `1973–2026`**), we estimate explicit country-dummy Fixed-Effects OLS regressions with country-clustered standard errors and finite-sample $t$-inference ($G-1$ df). All four specifications are reported side by side so sensitivity to extreme growth trimming, GDP conditioning, and accounting basis is transparent:

| Specification                                | N (Countries)   | GDP β (p)       | 2009 GFC β (p)   | 2020 COVID β (p)   | 2021 Rebound β (p)   |
|:---------------------------------------------|:----------------|:----------------|:-----------------|:-------------------|:---------------------|
| Primary Trimmed (|g|<=60%, 1974–2026)        | 496 (31)        | 1.33 (1.40e-05) | 7.843 (0.0012)   | -1.302 (0.6286)    | -2.577 (0.4144)      |
| Untrimmed Full Panel (1974–2026)             | 506 (31)        | 2.093 (0.1846)  | 4.344 (0.3926)   | 0.293 (0.9665)     | -8.723 (0.3579)      |
| Unconditional Year Shocks (No GDP Control)   | 496 (31)        | —               | 0.908 (0.7323)   | -9.723 (0.0056)    | 2.66 (0.4330)        |
| Pure-Lottery Gross Turnover Only (1985–2026) | 273 (17)        | 1.253 (0.0008)  | 7.936 (0.0027)   | 2.064 (0.6224)     | -1.47 (0.7656)       |

- **Sensitivity to Trimming (`10` excluded rows with `|real growth| > 60%`):** `CN 1988` (+1499.2%), `CN 1990` (+63.9%), `CN 1992` (+67.2%), `CN 1995` (+172.9%), `CN 1998` (+75.1%), `CN 1999` (+67.6%), `CN 2005` (+78.5%), `CZ 2012` (+62.9%), `HK 2022` (+69.4%), `KR 2003` (+317.6%). In the **trimmed conditional model**, real lottery sales co-move positively with GDP ($\beta_{\text{GDP}} = 1.33$, $p = 1.40e-05$) and the 2009 indicator is positive **conditional on GDP** ($\beta_{2009} = +7.84$ pp, $p = 0.0012$) — meaning sales declined *less* than their normal GDP elasticity predicted, NOT that sales boomed unconditionally (unconditional $\beta_{2009} = +0.91$ pp, $p = 0.7323$). In the **untrimmed panel**, neither GDP ($p = 0.1846$) nor 2009 ($p = 0.3926$) reaches statistical significance due to early high-variance launch years.
- **Pre-COVID Pure Macroeconomic Test (`1981–2019`, `n = 324` obs, `24` countries):** $\beta_{\text{GDP}} = 0.917$ ($p = 0.0199$), $\beta_{\Delta\text{Unemp}} = -0.819$ ($p = 0.0776$). Restricted to pure-lottery gross turnover (`1985–2019`, `n = 180`, `14` countries): $\beta_{\text{GDP}} = 0.891$ ($p = 0.0599$), $\beta_{\Delta\text{Unemp}} = -1.386$ ($p = 0.1216$).
- **2009 Great Recession Direct Snapshot (`n = 10` countries):** Median real GDP fell **`-2.87%`**, while median real lottery sales posted **`+1.07%`** (`70.0%` positive real growth).
- **2020 COVID-19 Retrospective Comparison (Post-Event Digital Share Caveat):** Across all `25` observed countries (`14` pure lottery, median **`+1.26%`**; `11` blended casino/sports, median **`-5.62%`** [SG (+6.14%), NO (+3.01%), HU (+2.63%), US (-2.02%), PL (-3.57%), DK (-5.62%), NL (-6.85%), SE (-10.99%), FI (-25.67%), GR (-29.37%), CA (-39.27%)]), `online_digital_sales_share_pct` is available for `17` countries and was **measured post-pandemic** (`{2022: 1, 2023: 1, 2024: 15}`), so it cannot identify a causal pre-lockdown channel effect. Across all `17` countries, Pearson $r = 0.076$ ($p = 0.7705$), Spearman $\rho = -0.011$ ($p = 0.9665$). Within pure-lottery markets (including all observed markets with digital share, **without excluding Taiwan**): higher-digital (`>=20%`, `n=6`: GB (+8.59%), DE (+8.06%), JP (+2.91%), CZ (+1.79%), AU (+0.72%), BE (-1.01%); median **`+2.35%`**) vs. lower-digital (`<20%`, `n=5`: TW (+11.05%), IE (+4.23%), FR (-7.87%), ES (-18.94%), CN (-26.25%); median **`-7.87%`**) do **not** differ significantly (two-sided Mann-Whitney $p = 0.4286$, one-sided $p = 0.2143$). In 2021, median real sales rebounded **`+5.47%`**.

### 2020 COVID-19 Shock Table (All Observed Countries)

| iso2   | country_name_en   | online_digital_sales_share_pct   |   digital_survey_year |   yoy_nominal_local_growth_pct |   yoy_real_local_growth_pct |   real_gdp_growth_pct | scope_flag            |
|:-------|:------------------|:---------------------------------|----------------------:|-------------------------------:|----------------------------:|----------------------:|:----------------------|
| LV     | Latvia            | —                                |                  2024 |                          18.34 |                       18.08 |                 -3.48 | pure_lottery          |
| TW     | Taiwan            | 0.0                              |                  2024 |                          10.83 |                       11.05 |                  3.4  | pure_lottery          |
| GB     | United Kingdom    | 51.0                             |                  2024 |                           9.66 |                        8.59 |                -10.05 | pure_lottery          |
| DE     | Germany           | 24.0                             |                  2023 |                           8.22 |                        8.06 |                 -4.03 | pure_lottery          |
| SG     | Singapore         | —                                |                  2023 |                           5.95 |                        6.14 |                 -3.61 | blended_casino_sports |
| IE     | Ireland           | 18.1                             |                  2024 |                           3.89 |                        4.23 |                  6.98 | pure_lottery          |
| NO     | Norway            | 81.0                             |                  2024 |                           4.34 |                        3.01 |                 -1.36 | blended_casino_sports |
| JP     | Japan             | 30.0                             |                  2022 |                           2.89 |                        2.91 |                 -4.28 | pure_lottery          |
| HU     | Hungary           | 33.0                             |                  2024 |                           6.04 |                        2.63 |                 -4.34 | blended_casino_sports |
| CZ     | Czechia           | 39.5                             |                  2024 |                           5.01 |                        1.79 |                 -5.3  | pure_lottery          |
| AU     | Australia         | 40.9                             |                  2024 |                           1.58 |                        0.72 |                 -0.11 | pure_lottery          |
| BE     | Belgium           | 27.0                             |                  2024 |                          -0.28 |                       -1.01 |                 -4.79 | pure_lottery          |
| US     | United States     | —                                |                  2024 |                          -0.81 |                       -2.02 |                 -2.08 | blended_casino_sports |
| PL     | Poland            | —                                |                  2024 |                          -0.32 |                       -3.57 |                 -2.04 | blended_casino_sports |
| DK     | Denmark           | 50.0                             |                  2024 |                          -5.22 |                       -5.62 |                 -1.78 | blended_casino_sports |
| NL     | Netherlands       | —                                |                  2024 |                          -5.67 |                       -6.85 |                 -3.87 | blended_casino_sports |
| FR     | France            | 14.0                             |                  2024 |                          -7.43 |                       -7.87 |                 -7.44 | pure_lottery          |
| SE     | Sweden            | 59.0                             |                  2024 |                         -10.55 |                      -10.99 |                 -1.93 | blended_casino_sports |
| IT     | Italy             | —                                |                  2024 |                         -17.46 |                      -17.35 |                 -8.72 | pure_lottery          |
| ES     | Spain             | 3.0                              |                  2024 |                         -19.2  |                      -18.94 |                -10.94 | pure_lottery          |
| FI     | Finland           | 60.0                             |                  2024 |                         -25.46 |                      -25.67 |                 -2.49 | blended_casino_sports |
| CN     | China             | 0.0                              |                  2024 |                         -24.47 |                      -26.25 |                  2.34 | pure_lottery          |
| GR     | Greece            | 32.0                             |                  2024 |                         -30.26 |                      -29.37 |                 -9.2  | blended_casino_sports |
| HK     | Hong Kong         | —                                |                  2021 |                         -39.03 |                      -39.18 |                 -6.54 | pure_lottery          |
| CA     | Canada            | —                                |                  2022 |                         -38.84 |                      -39.27 |                 -5.04 | blended_casino_sports |

### 2009 Great Recession Scorecard (Real Lottery Sales Growth vs. Real GDP Growth)

| iso2   | country_name_en   |   yoy_nominal_local_growth_pct |   yoy_real_local_growth_pct |   real_gdp_growth_pct |   delta_unemp_pp | scope_flag            |
|:-------|:------------------|-------------------------------:|----------------------------:|----------------------:|-----------------:|:----------------------|
| CN     | China             |                          25.17 |                       26.08 |                  9.41 |             0.13 | pure_lottery          |
| FR     | France            |                           8.63 |                        8.53 |                 -2.82 |             1.74 | pure_lottery          |
| FI     | Finland           |                           5.62 |                        5.62 |                 -8.08 |             1.88 | blended_casino_sports |
| AU     | Australia         |                           7.35 |                        5.49 |                  1.93 |             1.32 | pure_lottery          |
| GB     | United Kingdom    |                           3.68 |                        1.69 |                 -4.59 |             1.93 | pure_lottery          |
| KR     | South Korea       |                           3.22 |                        0.46 |                  0.82 |             0.4  | pure_lottery          |
| CA     | Canada            |                           0.47 |                        0.17 |                 -2.92 |             2.18 | blended_casino_sports |
| US     | United States     |                          -0.87 |                       -0.51 |                 -2.58 |             3.47 | blended_casino_sports |
| CZ     | Czechia           |                          -2.34 |                       -3.33 |                 -4.8  |             2.27 | pure_lottery          |
| JP     | Japan             |                          -5.22 |                       -3.92 |                 -5.94 |             1.07 | pure_lottery          |

---

## 2. Unclaimed Prize Economy (Mixed-Vintage Scenario Estimate)

Auditing **37 annual unclaimed prize records** (`24` with USD amounts), **33 permanently expired record tickets**, and **2 still-active unclaimed jackpot records** across 22 countries yields a **mixed-vintage scenario estimate** of **$3.12B** combining the national US audit benchmark (**$2.04B**, 2013–2017 audit range up to $2.89B/yr in press reports; individual US state rows are excluded from this sum to prevent double counting) plus **17 non-US operators** (**$1.08B** across heterogeneous fiscal years).
- **Exploratory Claim-Window Association (`n = 9` reporting jurisdictions, incl. US states):** Spearman $\rho = -0.624$ ($p = 0.0727$); directional only and not significant at $\alpha=0.05$.

### Top 12 Annual Unclaimed Prize Records Worldwide

| iso2   | jurisdiction_name                                             | year_or_draw_date   | amount_usd   | pct_of_annual_prizes   |   claim_deadline_days | expired_funds_destination                                                                                                                                                                                 |
|:-------|:--------------------------------------------------------------|:--------------------|:-------------|:-----------------------|----------------------:|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| US     | United States (National 45 States + DC/PR/VI Aggregate)       | 2013-2017_audit     | $2.04B       | —                      |                   180 | Varies by state statute: state education funds, general funds, senior programs, veterans funds, or recycled into future prize pools/promotions.                                                           |
| FR     | France (FDJ — Loto, EuroMillions, Amigo & Scratch Games)      | 2023                | $228.0M      | —                      |                    60 | Since 2019 Loi PACTE privatization reform: non-jackpot unclaimed prizes transfer directly to the French State general budget; Rank-1 jackpots enter FDJ promotional reserve for Super Loto/Mega Jackpots. |
| CN     | China (Welfare + Sports Lotteries National Aggregate)         | 2024                | $217.5M      | —                      |                    60 | 100% retained by provincial treasuries and incorporated directly into the Lottery Public Welfare Fund (彩票公益金) under Regulations on Administration of Lotteries.                                           |
| IT     | Italy (ADM — Physical Retail Lotteries & Gaming Network)      | 2022                | $163.8M      | —                      |                    60 | 100% transferred to the Italian State Treasury (Erario).                                                                                                                                                  |
| GB     | United Kingdom (The National Lottery)                         | 2024                | $138.4M      | 2.351                  |                   180 | 100% of expired prizes plus accumulated Players Trust interest transfer to the National Lottery Distribution Fund (NLDF) for UK Good Causes (arts, sport, heritage, community).                           |
| US     | United States — Florida                                       | 2024                | $127.3M      | 2.035                  |                   180 | 80% transferred to Florida Educational Enhancement Trust Fund (EETF); 20% retained in future prize pools/promotions (Fla. Stat. §24.115).                                                                 |
| US     | United States — Texas                                         | 2024                | $80.3M       | —                      |                   180 | Allocated by Texas Gov. Code §466.408: $77,709,016.35 to Foundation School Fund, $2,147,391.14 to Fund for Veterans' Assistance, and $439,443.00 to HHSC Teaching Hospital.                               |
| BR     | Brazil (CAIXA Federal Lotteries Aggregate)                    | 2024                | $77.3M       | 4.906                  |                    90 | 100% earmarked by Federal Law No. 13.756/2018 directly to FIES (Fundo de Financiamento Estudantil — federal higher-education student loan fund).                                                          |
| JP     | Japan (Takarakuji — Jumbo, Loto 6/7, Numbers & Scratch)       | 2024                | $68.2M       | 2.89                   |                   365 | 100% distributed to Japan's 47 prefectures and 20 designated major cities for local public infrastructure, welfare, disaster recovery, and schools.                                                       |
| US     | United States — California                                    | 2024                | $67.1M       | 1.113                  |                   180 | 100% allocated directly to California Public Education Fund (California Lottery Act of 1984, Gov. Code §8880.321).                                                                                        |
| US     | United States — Georgia                                       | 2024                | $55.3M       | —                      |                   180 | Applied against prize expense and transferred to Georgia Lottery for Education Account (HOPE Scholarship & Pre-K), with first $200,000/yr to Dept. of Behavioral Health.                                  |
| ES     | Spain (SELAE — Lotería Nacional Verified Transparency Series) | 2024                | $52.0M       | —                      |                    90 | Retained as SELAE extraordinary operating revenue and remitted via dividends/corporate tax directly to the Spanish Treasury (Hacienda).                                                                   |

### World-Record Permanently Unclaimed Individual Tickets (Top 12 — Excl. Active Claimable Tickets)

| iso2   | jurisdiction_name                                    | game_id               | year_or_draw_date   | amount_usd   |   claim_deadline_days | expired_funds_destination                                                                                                         |
|:-------|:-----------------------------------------------------|:----------------------|:--------------------|:-------------|----------------------:|:----------------------------------------------------------------------------------------------------------------------------------|
| US     | United States — California (Encino, Los Angeles)     | us_mega_millions      | 2023-12-08          | $197.5M      |                   365 | 100% transferred to California Public Education Fund.                                                                             |
| US     | United States — Ohio (Huber Heights)                 | us_powerball          | 2024-07-03          | $138.0M      |                   180 | Cash pool contributions returned proportionally to participating Powerball states (Ohio share to Lottery Profits Education Fund). |
| GB     | United Kingdom — Hertfordshire (Stevenage & Hitchin) | eu_euromillions       | 2012-06-08          | $84.1M       |                   180 | 100% transferred (plus accumulated Players Trust interest) to National Lottery Good Causes.                                       |
| US     | United States — Georgia (Tallapoosa)                 | us_powerball          | 2011-06-29          | $77.1M       |                   180 | Cash contributions returned proportionally to participating MUSL Powerball member states.                                         |
| US     | United States — New York (Brooklyn)                  | us_mega_millions      | 2002-12-24          | $68.0M       |                   365 | Cash contributions returned proportionally to participating Mega Millions states.                                                 |
| US     | United States — California (Chatsworth, Los Angeles) | us_ca_superlotto_plus | 2015-08-08          | $63.0M       |                   180 | 100% transferred to California Public Education Fund.                                                                             |
| US     | United States — Indiana (Indianapolis)               | us_powerball          | 2002-09-14          | $51.7M       |                   180 | Cash contributions returned proportionally to participating Powerball states.                                                     |
| CA     | Canada — Ontario (Scarborough, Toronto)              | ca_lotto_max          | 2022-06-28          | $50.1M       |                   365 | 100% returned to Interprovincial Lottery Corporation (ILC) national prize pool for future bonus/jackpot draws.                    |
| US     | United States — New York (Brooklyn)                  | us_mega_millions      | 2003-04-25          | $46.0M       |                   365 | Cash contributions returned proportionally to participating Mega Millions states.                                                 |
| US     | United States — Florida (Kissimmee)                  | us_fl_lotto           | 2023-06-14          | $44.0M       |                   180 | 80% to Florida Educational Enhancement Trust Fund (EETF); 20% to future Florida Lottery prize pools.                              |
| US     | United States — Florida (Jacksonville)               | us_mega_millions      | 2023-08-15          | $36.0M       |                   180 | Cash contributions returned proportionally to Mega Millions participating states (Florida share 80% EETF / 20% prize pool).       |
| US     | United States — Michigan (East Lansing)              |                       | 1998                | $34.0M       |                   365 | 100% transferred to Michigan State School Aid Fund.                                                                               |

---

## 3. Charity & Postcode Lotteries vs. Gross-Sales National Lottery Markets

Descriptive comparison of **40 audited charity, postcode, class & prize-linked savings records** (`charity_and_postcode_lotteries.csv`) against **gross-sales national lottery markets** (`prizes_coverage_pct >= 80%` for observed RTP across multiple institutional models: `{'state_owned_corp': 7, 'single_concession': 6, 'subnational_monopolies': 5, 'state_agency': 4, 'multi_operator_licensed': 3}`; gross-sales sovereigns excluding `ggr_only_basis` and Italy's mixed-withholding scope for direct & total transfers — descriptive cross-sectional comparison, not 1:1 country-year matched):
- **Prize Payout (RTP):** Charity/postcode lotteries (`n=8`, median **`39.36%`**) have lower median RTP than observed gross-sales national lottery markets (`n=25`, median **`63.58%`**, difference `-24.22` pp, two-sided Mann-Whitney $p = 0.0002$).
- **Charity / Direct Good-Causes Share of Gross Sales:** Charity/postcode lotteries (`n=16`, median **`33.02%`**) allocate **`+17.36` pp** more of gross sales directly to beneficiaries than national lottery direct transfers (`n=52`, median **`15.66%`**, two-sided Mann-Whitney $p = 2.20e-05$), and **`+10.61` pp** relative to total state fiscal capture including gaming/winner taxes (`n=57`, median **`22.41%`**, two-sided $p = 0.0018$). *(Note: sample compositions and multi-country operator groups overlap; tests are descriptive.)*
- **Non-Overlapping Cumulative Charity Raised:** **$30.57B** retaining the consolidated `INTL` Novamedia group row while excluding its 5 national subsidiaries (or **$28.40B** summing country-level rows only).
- **Prize-Linked Savings Benchmark:** UK **NS&I Premium Bonds** preserve 100% of depositors' principal and distribute an annual interest-equivalent prize fund — economically distinct from ticket-consumption RTP.

### Top 12 Charity & Postcode Lotteries by Cumulative Funds Raised (USD)

| iso2   | lottery_name                                               | lottery_model                 |   founded_year | rtp_pct   | charity_share_pct   | annual_charity_raised_usd   | cumulative_charity_raised_usd   |
|:-------|:-----------------------------------------------------------|:------------------------------|---------------:|:----------|:--------------------|:----------------------------|:--------------------------------|
| INTL   | Postcode Lottery Group (Global Consolidated — 5 Countries) | postcode_lottery              |           1989 | 38.15     | 35.89               | $1.09B                      | $16.38B                         |
| NL     | Nationale Postcode Loterij                                 | postcode_lottery              |           1989 | —         | 40.0                | $410.2M                     | $9.49B                          |
| DE     | Aktion Mensch-Lotterie                                     | social_charity_lottery        |           1964 | —         | 40.73               | $271.2M                     | $5.65B                          |
| DE     | GlücksSpirale                                              | annuity_charity_lottery       |           1970 | 38.72     | 27.22               | $70.6M                      | $2.82B                          |
| GB     | People's Postcode Lottery                                  | postcode_lottery              |           2005 | 40.0      | 33.0                | $300.3M                     | $2.50B                          |
| DE     | Deutsche Fernsehlotterie (Ein Platz an der Sonne)          | social_charity_lottery        |           1956 | —         | 30.0                | $56.5M                      | $2.26B                          |
| SE     | Folkspel (Bingolotto & Sverigelotten)                      | association_charity_lottery   |           1989 | —         | —                   | $32.5M                      | $1.83B                          |
| SE     | Svenska Postkodlotteriet                                   | postcode_lottery              |           2005 | 43.3      | 26.43               | $107.0M                     | $1.79B                          |
| DE     | Deutsche Postcode Lotterie                                 | postcode_lottery              |           2016 | 30.0      | 30.0                | $93.4M                      | $375.2M                         |
| CA     | Princess Margaret Home Lottery                             | charity_home_raffle           |           1996 | —         | 33.05               | $35.5M                      | $337.6M                         |
| US     | St. Jude Dream Home Giveaway                               | charity_home_raffle           |           1991 | —         | —                   | —                           | $270.0M                         |
| GB     | Omaze Million Pound House Draw UK                          | commercial_prize_draw_charity |           2020 | —         | —                   | —                           | $197.5M                         |

---

## 4. Global Law, Winner Anonymity & Governance Census

Our `lottery_regulation_and_governance` table covers **152 jurisdictions** (**106 national/territories + 46 US lottery jurisdictions**), alongside **225 catalog entries** (`223` sovereign states/territories + `INTL` supranational + `JG` World Bank Channel Islands aggregate) in `countries.csv`.

### Winner Anonymity Rules: Sovereign Nations vs. US States

| winner_anonymity_rule           |   national |   us_state |
|:--------------------------------|-----------:|-----------:|
| anonymous_by_right              |         83 |         12 |
| conditional_threshold_anonymity |          1 |         14 |
| limited_name_city_only          |          9 |          1 |
| not_applicable                  |          7 |          0 |
| not_reported                    |          1 |          0 |
| public_disclosure_mandated      |          5 |         12 |
| trust_or_llc_allowed            |          0 |          7 |

### Minimum Legal Age Distribution (Explicitly Separating Unreported Entries)

| min_legal_age   |   n_jurisdictions |
|:----------------|------------------:|
| 18              |               135 |
| Not reported    |                 6 |
| 21              |                 5 |
| 16              |                 2 |
| 20              |                 2 |
| 19              |                 2 |

### Online Lottery Legality & WLA Responsible Gaming Certification

| online_lottery_legality   |   national |   us_state |
|:--------------------------|-----------:|-----------:|
| banned                    |         21 |         16 |
| grey_unregulated          |          0 |         11 |
| legal_capped              |          2 |          0 |
| legal_licensed_multi      |         19 |          2 |
| legal_state_monopoly      |         64 |         17 |

| wla_rg_certification_level   |   national |   us_state |
|:-----------------------------|-----------:|-----------:|
| Not reported / Unverified    |         30 |         28 |
| WLA RGF Level 2              |         17 |          5 |
| WLA RGF Level 3              |          8 |          5 |
| WLA RGF Level 4              |         51 |          8 |

---

## 5. Cross-Cultural Conscious Selection (`76` Games, `76` Regimes, `37` Jurisdictions) & Exploratory Quick-Pick Check

Across **358,918 draws with verified `jackpot_winners` in `45` jurisdictions**, Study 3's unified single-regime sample covers **76 games (76 game-regimes) across 37 jurisdictions** (see [`NOVEL_EMPIRICAL_STUDIES.md`](NOVEL_EMPIRICAL_STUDIES.md) for zero-inclusive `log(1+w)` and game-clustered SEs):

| cultural_sphere   |   n_games |   n_countries |   n_all_draws_fe |   n_winning_draws_fe |   beta_cal_all_log1p |   p_cal_all_hc3 |   p_cal_all_cluster |   beta_cal_any_win |   beta_cal_pos_logw |   pos_mult_0_to_100pct |   p_cal_pos_hc3 |   p_cal_pos_cluster |   beta_digit8_pos |   p_digit8_hc3 |   beta_digit4_pos |   p_digit4_hc3 |   beta_consec_pos |
|:------------------|----------:|--------------:|-----------------:|---------------------:|---------------------:|----------------:|--------------------:|-------------------:|--------------------:|-----------------------:|----------------:|--------------------:|------------------:|---------------:|------------------:|---------------:|------------------:|
| Anglo-Pacific     |        20 |             4 |            49627 |                12552 |               0.1976 |    6.81263e-117 |          0.00122582 |             0.1657 |              0.3687 |                   1.45 |     6.11342e-51 |         0.000440406 |           -0.0212 |       0.556985 |           -0.0786 |      0.0214428 |           -0.0326 |
| Latin America     |         8 |             5 |            23391 |                 4487 |               0.1901 |    1.22858e-50  |          0.0311742  |             0.1567 |              0.3672 |                   1.44 |     5.90973e-19 |         0.00124277  |           -0.0344 |       0.580516 |           -0.0098 |      0.868532  |           -0.0187 |
| Europe            |        32 |            19 |            71669 |                21418 |               0.1797 |    2.44563e-104 |          0.00393953 |             0.1239 |              0.326  |                   1.39 |     1.74383e-52 |         0.0279112   |            0.0147 |       0.632548 |            0.0216 |      0.460121  |           -0.06   |
| East & SE Asia    |        11 |             7 |            16298 |                 7958 |               0.2374 |    3.04003e-24  |          0.0181971  |             0.1519 |              0.2957 |                   1.34 |     3.55241e-11 |         0.051585    |            0.0814 |       0.197745 |           -0.1084 |      0.064207  |            0.0181 |
| South Africa (ZA) |         4 |             1 |             5113 |                 3118 |               0.1689 |    4.67821e-05  |          0.0782015  |             0.1137 |              0.1613 |                   1.18 |     0.0147532   |         0.232276    |           -0.0357 |       0.686447 |            0.0285 |      0.740263  |           -0.0767 |
| Israel (IL)       |         1 |             1 |              384 |                  141 |               0.4193 |    0.00251422   |                     |             0.4487 |              0.1351 |                   1.14 |     0.478872    |                     |           -0.022  |       0.940872 |           -0.1    |      0.714926  |            0.0478 |

### Exploratory Cross-National Check: Manual-Pick Share vs. Median Calendar Slope (`n = 8` Overlapping Countries of `9` with Quick-Pick Data)
- Pearson $r = 0.535$ ($p = 0.1721$), Spearman $\rho = 0.561$ ($p = 0.1479$). *(Exploratory only given small $n$, heterogeneous survey years, and estimated game slopes.)*

| iso2   | country_name_en   |   quick_pick_share_pct |   manual_pick_share_pct |   n_games |   n_regimes |   total_winning_draws |   median_cal_ratio |   median_ols_beta_cal |   median_spearman_rho |
|:-------|:------------------|-----------------------:|------------------------:|----------:|------------:|----------------------:|-------------------:|----------------------:|----------------------:|
| AT     | Austria           |                   50   |                    50   |         1 |           1 |                  1837 |               1.71 |                 0.255 |                 0.094 |
| FR     | France            |                   50   |                    50   |         1 |           1 |                  3911 |               3.48 |                 0.989 |                 0.212 |
| PL     | Poland            |                   50   |                    50   |         4 |           4 |                  4282 |               1.45 |                 0.104 |                 0.061 |
| GB     | United Kingdom    |                   52.5 |                    47.5 |         2 |           2 |                  1860 |               1.88 |                 0.374 |                 0.143 |
| CA     | Canada            |                   56.5 |                    43.5 |         2 |           2 |                  1215 |               1.68 |                 0.213 |                 0.069 |
| NZ     | New Zealand       |                   61   |                    39   |         1 |           1 |                   145 |               1.45 |                 0.271 |                 0.032 |
| KR     | South Korea       |                   67   |                    29   |         1 |           1 |                  1165 |               1.14 |                 0.018 |                 0.015 |
| US     | United States     |                   75   |                    25   |        13 |          13 |                  8235 |               1.8  |                 0.076 |                 0.056 |

---

## 6. Planetary Hardware-vs.-Randomness Census (`262` Mapped Games Globally Across `78` Jurisdictions; `255` Matched Tested Games in This Build)

Our global hardware registry (`draw_hardware_and_rng`) covers **`262` games across `78` jurisdictions** (`78` overlapping with this build's `120` draw jurisdictions). Joining it to `draw_statistics` in this build matches **`453` of `828` tested regimes** across **`255` games** and **`74` jurisdictions** (1,976,023 primary draws):
- **Consistent Era-Resolved Comparator:** Pneumatic Air-Mix (`11.11%` nominal $p<0.05$, `n=225`) vs. Gravity-Pick (`7.27%`, `n=110`, two-sided Fisher $p = 0.3311$) and vs. Era-Resolved Digital/Quantum RNG (`6.45%`, `n=62`, two-sided Fisher $p = 0.3479$). Neither difference is statistically significant at $\alpha=0.05$, and regimes within the same game are not independent.
- **Verification Tier Discipline:** Among the nine historical planetary anomalies dissected in [`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) and [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md), **five** (`cn_dlt` (archived 500.com 962/962), `lt_jega`, `de_spiel_77`, `ua_keno`, `ca_ontario_daily_keno`) have full-window archived dual-source verification, **`ca_quebec_banco`** has a **partial sampled-window** official verification (**`2,923 / 7,305`** draws across 8 sampled years inside `1994–2013` [`1994, 1995, 2000, 2005, 2008, 2010, 2012, 2013`] plus `730` post-window draws in `2015` and `2018` = `3,653 / 3,653` archived matches), and **`au_super_66`** (official Lotterywest CSV), **`ci_loto_bonheur_5_90`** (official LONACI API), and **`lv_keno`** (single mirror archive) remain **single-source** pending archived full-window second-source files. At most **seven of the nine** occurred during physical-machine eras (`ca_ontario_daily_keno` and `ci_loto_bonheur_5_90` Digital occurred in digital/RNG-documented environments).

| draw_mechanism_type         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   pct_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|------------------:|---------------:|
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |             25    |              0 |
| hybrid_physical_to_rng      |          57 |        28 |        346220 |                1.0791 |             19.3  |              4 |
| wooden_boxwood_brass_drum   |           6 |         3 |           727 |                1.2545 |             16.67 |              0 |
| pneumatic_air_mix           |         225 |       128 |       1043240 |                1.0414 |             11.11 |              6 |
| digital_rng                 |          49 |        39 |        292643 |                0.9578 |              8.16 |              1 |
| gravity_pick_drum           |         110 |        53 |        168380 |                0.9905 |              7.27 |              1 |
| hardware_quantum_rng        |           2 |         2 |         16060 |                1.0704 |              0    |              0 |
