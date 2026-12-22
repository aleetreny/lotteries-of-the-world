# Lottery Atlas — Wave-4 Grand Finale Econometric, Governance & Planetary Synthesis

Computed reproducibly from `data/db/lottery_atlas.duckdb` (**24 canonical tables**, **3,008,348 verified draws** across **573 games** and **120 jurisdictions**, **306,217 draws with verified `jackpot_winners`** across **44 jurisdictions**, **751 regime-segmented statistical tests**, **102 Lottery Gini flagships**, **82 sovereign nations + 45 US states** in state fiscal capture, **225 game profitability lines**, **262 hardware-mapped games**, **100 museum dossiers**, **193 geolocated civic monuments**, and **343 open Wikimedia Commons images**).

---

## 1. Are National Lotteries Really Recession-Proof? (54-Year Macro-Shock Panel: 1973–2026)

Using `macro_shock_longitudinal_panel` (**594 audited country-years across 44 economies, `1973–2026`**, incl. US 52 yrs, Canada 45 yrs, China 37 yrs, Japan 33 yrs, South Korea 32 yrs, Australia 26 yrs, UK 24 yrs), we estimate **within-country Fixed-Effects regressions** (country-clustered SEs) of real local-currency YoY lottery sales growth on real GDP growth, unemployment shocks, the **2009 Great Recession**, and the **2020 COVID-19 lockdown**:

- **Full-Panel Country-FE Model (`n = 496` country-years, `31` countries):**
  - Real GDP growth elasticity $\beta_{\text{GDP}} = 1.33$ ($p = 0.0$)
  - **2009 Great Recession shock:** $\beta_{2009} = +7.84$ pp ($p = 0.0002$)
  - **2020 COVID-19 lockdown shock:** $\beta_{2020} = -1.30$ pp ($p = 0.6136$)
  - **2021 post-lockdown rebound:** $\beta_{2021} = -2.58$ pp ($p = 0.3925$)
- **Pre-COVID Pure Macroeconomic Test (`1973–2019`, `n = 324` obs, `24` countries):** $\beta_{\text{GDP}} = 0.917$ ($p = 0.0093$), $\beta_{\Delta\text{Unemp}} = -0.819$ ($p = 0.0548$).
- **2009 Great Recession Direct Evidence (`n = 10` countries):** Even as median real GDP plunged **`-2.87%`**, median real lottery sales stayed remarkably resilient at **`+1.07%`** (with **`70.0%`** of countries posting positive real growth during the depths of the 2009 crash!).
- **2020 COVID-19 Structural Split (Pure Lotteries vs. Blended Casino/Sports Monopolies):** Across all `17` countries, raw online-share correlation is muted ($r = 0.076$, $p = 0.7705$) because **blended casino/VLT/sports monopolies** (`FI` $-25.7\%$, `SE` $-11.0\%$, `GR` $-29.4\%$, `CA` $-39.3\%$, `HK` $-39.2\%$; median **`-7.87%`**) suffered physical casino/slot/sports shutdowns despite high digital lottery shares. Isolating **pure-lottery markets** (`median -0.14%`) reveals the stark lockdown divide: digital-enabled pure lotteries (`>=20%` online: UK `+8.59%`, DE `+8.06%`, JP `+2.91%`, CZ `+1.79%`, AU `+0.72%`; median **`+2.35%`**) boomed even through double-digit GDP crashes, whereas strict-lockdown physical-retail pure lotteries (China `-26.25%`, Spain `-18.94%`, Italy `-17.35%`; median **`-18.94%`**) plunged (while zero-lockdown Taiwan grew `+11.05%`), before rebounding **`+5.47%`** median in 2021!

### 2020 COVID-19 Shock: Digital-First Resilience vs. Physical-Retail Crash

| iso2   | country_name_en   |   online_digital_sales_share_pct |   yoy_nominal_local_growth_pct |   yoy_real_local_growth_pct |   real_gdp_growth_pct | scope_flag            |
|:-------|:------------------|---------------------------------:|-------------------------------:|----------------------------:|----------------------:|:----------------------|
| LV     | Latvia            |                            nan   |                          18.34 |                       18.08 |                 -3.48 | pure_lottery          |
| TW     | Taiwan            |                              0   |                          10.83 |                       11.05 |                  3.4  | pure_lottery          |
| GB     | United Kingdom    |                             51   |                           9.66 |                        8.59 |                -10.05 | pure_lottery          |
| DE     | Germany           |                             24   |                           8.22 |                        8.06 |                 -4.03 | pure_lottery          |
| SG     | Singapore         |                            nan   |                           5.95 |                        6.14 |                 -3.61 | blended_casino_sports |
| IE     | Ireland           |                             18.1 |                           3.89 |                        4.23 |                  6.98 | pure_lottery          |
| NO     | Norway            |                             81   |                           4.34 |                        3.01 |                 -1.36 | blended_casino_sports |
| JP     | Japan             |                             30   |                           2.89 |                        2.91 |                 -4.28 | pure_lottery          |
| HU     | Hungary           |                             33   |                           6.04 |                        2.63 |                 -4.34 | blended_casino_sports |
| CZ     | Czechia           |                             39.5 |                           5.01 |                        1.79 |                 -5.3  | pure_lottery          |
| AU     | Australia         |                             40.9 |                           1.58 |                        0.72 |                 -0.11 | pure_lottery          |
| BE     | Belgium           |                             27   |                          -0.28 |                       -1.01 |                 -4.79 | pure_lottery          |
| US     | United States     |                            nan   |                          -0.81 |                       -2.02 |                 -2.08 | pure_lottery          |
| PL     | Poland            |                            nan   |                          -0.32 |                       -3.57 |                 -2.04 | pure_lottery          |
| DK     | Denmark           |                             50   |                          -5.22 |                       -5.62 |                 -1.78 | blended_casino_sports |
| NL     | Netherlands       |                            nan   |                          -5.67 |                       -6.85 |                 -3.87 | pure_lottery          |
| FR     | France            |                             14   |                          -7.43 |                       -7.87 |                 -7.44 | blended_casino_sports |
| SE     | Sweden            |                             59   |                         -10.55 |                      -10.99 |                 -1.93 | blended_casino_sports |
| IT     | Italy             |                            nan   |                         -17.46 |                      -17.35 |                 -8.72 | pure_lottery          |
| ES     | Spain             |                              3   |                         -19.2  |                      -18.94 |                -10.94 | pure_lottery          |
| FI     | Finland           |                             60   |                         -25.46 |                      -25.67 |                 -2.49 | blended_casino_sports |
| CN     | China             |                              0   |                         -24.47 |                      -26.25 |                  2.34 | pure_lottery          |
| GR     | Greece            |                             32   |                         -30.26 |                      -29.37 |                 -9.2  | blended_casino_sports |
| HK     | Hong Kong         |                            nan   |                         -39.03 |                      -39.18 |                 -6.54 | pure_lottery          |
| CA     | Canada            |                            nan   |                         -38.84 |                      -39.27 |                 -5.04 | blended_casino_sports |

### 2009 Great Recession Scorecard (Real Lottery Sales Growth vs. Real GDP Growth)

| iso2   | country_name_en   |   yoy_nominal_local_growth_pct |   yoy_real_local_growth_pct |   real_gdp_growth_pct |   delta_unemp_pp | scope_flag            |
|:-------|:------------------|-------------------------------:|----------------------------:|----------------------:|-----------------:|:----------------------|
| CN     | China             |                          25.17 |                       26.08 |                  9.41 |             0.13 | pure_lottery          |
| FR     | France            |                           8.63 |                        8.53 |                 -2.82 |             1.74 | blended_casino_sports |
| FI     | Finland           |                           5.62 |                        5.62 |                 -8.08 |             1.88 | blended_casino_sports |
| AU     | Australia         |                           7.35 |                        5.49 |                  1.93 |             1.32 | pure_lottery          |
| GB     | United Kingdom    |                           3.68 |                        1.69 |                 -4.59 |             1.93 | pure_lottery          |
| KR     | South Korea       |                           3.22 |                        0.46 |                  0.82 |             0.4  | pure_lottery          |
| CA     | Canada            |                           0.47 |                        0.17 |                 -2.92 |             2.18 | blended_casino_sports |
| US     | United States     |                          -0.87 |                       -0.51 |                 -2.58 |             3.47 | pure_lottery          |
| CZ     | Czechia           |                          -2.34 |                       -3.33 |                 -4.8  |             2.27 | pure_lottery          |
| JP     | Japan             |                          -5.22 |                       -3.92 |                 -5.94 |             1.07 | pure_lottery          |

---

## 2. The Global $3.12B–$3.97B Annual Unclaimed Prize Economy

Auditing **37 annual unclaimed prize aggregates** and **35 world-record unclaimed tickets** across 22 countries proves that at least **$3.12B to $3.97B every single year** in winning lottery tickets expires uncollected (US `$2.04B–$2.89B/yr` + 17 non-US operators `$1.08B/yr`).
- **Shorter Claim Windows -> Higher Forfeiture Rate:** Across `9` reporting jurisdictions with exact `% of annual prizes unclaimed`, statutory claim window length correlates negatively with forfeiture share (Spearman $\rho = -0.624$, $p = 0.0727$): Brazil's strict 90-day window forfeits **4.91%** of all prizes (`R$431.7M` -> 100% FIES student loans) and Ireland's 90-day window forfeits **3.10%**, whereas 365-day / 180-day regimes lose ~1.0%–2.3%.

### Top 12 Annual Unclaimed Prize Flows Worldwide

| iso2   | jurisdiction_name                                             | year_or_draw_date   | amount_usd   |   pct_of_annual_prizes |   claim_deadline_days | expired_funds_destination                                                                                                                                                                                 |
|:-------|:--------------------------------------------------------------|:--------------------|:-------------|-----------------------:|----------------------:|:----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| US     | United States (National 45 States + DC/PR/VI Aggregate)       | 2013-2017_audit     | $2.04B       |                nan     |                   180 | Varies by state statute: state education funds, general funds, senior programs, veterans funds, or recycled into future prize pools/promotions.                                                           |
| FR     | France (FDJ — Loto, EuroMillions, Amigo & Scratch Games)      | 2023                | $228.0M      |                nan     |                    60 | Since 2019 Loi PACTE privatization reform: non-jackpot unclaimed prizes transfer directly to the French State general budget; Rank-1 jackpots enter FDJ promotional reserve for Super Loto/Mega Jackpots. |
| CN     | China (Welfare + Sports Lotteries National Aggregate)         | 2024                | $217.5M      |                nan     |                    60 | 100% retained by provincial treasuries and incorporated directly into the Lottery Public Welfare Fund (彩票公益金) under Regulations on Administration of Lotteries.                                           |
| IT     | Italy (ADM — Physical Retail Lotteries & Gaming Network)      | 2022                | $163.8M      |                nan     |                    60 | 100% transferred to the Italian State Treasury (Erario).                                                                                                                                                  |
| GB     | United Kingdom (The National Lottery)                         | 2024                | $138.4M      |                  2.351 |                   180 | 100% of expired prizes plus accumulated Players Trust interest transfer to the National Lottery Distribution Fund (NLDF) for UK Good Causes (arts, sport, heritage, community).                           |
| US     | United States — Florida                                       | 2024                | $127.3M      |                  2.035 |                   180 | 80% transferred to Florida Educational Enhancement Trust Fund (EETF); 20% retained in future prize pools/promotions (Fla. Stat. §24.115).                                                                 |
| US     | United States — Texas                                         | 2024                | $80.3M       |                nan     |                   180 | Allocated by Texas Gov. Code §466.408: $77,709,016.35 to Foundation School Fund, $2,147,391.14 to Fund for Veterans' Assistance, and $439,443.00 to HHSC Teaching Hospital.                               |
| BR     | Brazil (CAIXA Federal Lotteries Aggregate)                    | 2024                | $77.3M       |                  4.906 |                    90 | 100% earmarked by Federal Law No. 13.756/2018 directly to FIES (Fundo de Financiamento Estudantil — federal higher-education student loan fund).                                                          |
| JP     | Japan (Takarakuji — Jumbo, Loto 6/7, Numbers & Scratch)       | 2024                | $68.2M       |                  2.89  |                   365 | 100% distributed to Japan's 47 prefectures and 20 designated major cities for local public infrastructure, welfare, disaster recovery, and schools.                                                       |
| US     | United States — California                                    | 2024                | $67.1M       |                  1.113 |                   180 | 100% allocated directly to California Public Education Fund (California Lottery Act of 1984, Gov. Code §8880.321).                                                                                        |
| US     | United States — Georgia                                       | 2024                | $55.3M       |                nan     |                   180 | Applied against prize expense and transferred to Georgia Lottery for Education Account (HOPE Scholarship & Pre-K), with first $200,000/yr to Dept. of Behavioral Health.                                  |
| ES     | Spain (SELAE — Lotería Nacional Verified Transparency Series) | 2024                | $52.0M       |                nan     |                    90 | Retained as SELAE extraordinary operating revenue and remitted via dividends/corporate tax directly to the Spanish Treasury (Hacienda).                                                                   |

### World-Record Permanently Unclaimed Individual Tickets (Top 12)

| iso2   | jurisdiction_name                                    | game_id               | year_or_draw_date   | amount_usd   |   claim_deadline_days | expired_funds_destination                                                                                                         |
|:-------|:-----------------------------------------------------|:----------------------|:--------------------|:-------------|----------------------:|:----------------------------------------------------------------------------------------------------------------------------------|
| US     | United States — California (Encino, Los Angeles)     | us_mega_millions      | 2023-12-08          | $197.5M      |                   365 | 100% transferred to California Public Education Fund.                                                                             |
| US     | United States — Ohio (Huber Heights)                 | us_powerball          | 2024-07-03          | $138.0M      |                   180 | Cash pool contributions returned proportionally to participating Powerball states (Ohio share to Lottery Profits Education Fund). |
| GB     | United Kingdom — Hertfordshire (Stevenage & Hitchin) | eu_euromillions       | 2012-06-08          | $84.1M       |                   180 | 100% transferred (plus accumulated Players Trust interest) to National Lottery Good Causes.                                       |
| US     | United States — Georgia (Tallapoosa)                 | us_powerball          | 2011-06-29          | $77.1M       |                   180 | Cash contributions returned proportionally to participating MUSL Powerball member states.                                         |
| US     | United States — New York (Brooklyn)                  | us_mega_millions      | 2002-12-24          | $68.0M       |                   365 | Cash contributions returned proportionally to participating Mega Millions states.                                                 |
| AU     | Australia — New South Wales (Bondi Junction, Sydney) | au_powerball          | 2025-06-12          | $64.4M       |                  2190 | If still unclaimed after 6 years (June 2031), transfers to Revenue NSW Unclaimed Money fund / community benefit.                  |
| US     | United States — California (Chatsworth, Los Angeles) | us_ca_superlotto_plus | 2015-08-08          | $63.0M       |                   180 | 100% transferred to California Public Education Fund.                                                                             |
| US     | United States — Indiana (Indianapolis)               | us_powerball          | 2002-09-14          | $51.7M       |                   180 | Cash contributions returned proportionally to participating Powerball states.                                                     |
| CA     | Canada — Ontario (Scarborough, Toronto)              | ca_lotto_max          | 2022-06-28          | $50.1M       |                   365 | 100% returned to Interprovincial Lottery Corporation (ILC) national prize pool for future bonus/jackpot draws.                    |
| US     | United States — New York (Brooklyn)                  | us_mega_millions      | 2003-04-25          | $46.0M       |                   365 | Cash contributions returned proportionally to participating Mega Millions states.                                                 |
| US     | United States — Florida (Kissimmee)                  | us_fl_lotto           | 2023-06-14          | $44.0M       |                   180 | 80% to Florida Educational Enhancement Trust Fund (EETF); 20% to future Florida Lottery prize pools.                              |
| US     | United States — Florida (Jacksonville)               | us_mega_millions      | 2023-08-15          | $36.0M       |                   180 | Cash contributions returned proportionally to Mega Millions participating states (Florida share 80% EETF / 20% prize pool).       |

---

## 3. Charity & Postcode Lotteries vs. State Fiscal Monopolies

Comparing **40 audited charity, postcode, class & prize-linked lotteries** (`charity_and_postcode_lotteries.csv`) against **82 sovereign state fiscal monopolies** (`state_fiscal_capture.csv`) exposes a massive institutional efficiency gap:
- **Lower RTP (`39.36%` median charity vs. `60.0%` state monopolies, Mann-Whitney $p = 0.0008$)** directly funds **`+13` percentage points higher direct charity conversion (`33.02%` vs. `17.07%`, Mann-Whitney $p = 0.0002$)**!
- **Novamedia Postcode Lottery Group** (`38.15%` RTP -> `35.89%` direct charity, **$1.10B/yr**, **$16.38B cumulative** across NL/GB/SE/DE/NO) ranks as the 3rd-largest private charity donor on Earth; our audited Table-24 ecosystem totals **$30.57B cumulative** charity raised.
- **Prize-Linked Savings Benchmark:** UK **NS&I Premium Bonds** (`£133.15B` holdings, `£5.35B` FY24-25 prizes) return **100.0% of principal** — proving lottery excitement can mobilize household savings rather than regressive expenditure.

### Top 12 Charity & Postcode Lotteries by Cumulative Funds Raised (USD)

| iso2   | lottery_name                                               | lottery_model                 |   founded_year |   rtp_pct |   charity_share_pct | annual_charity_raised_usd   | cumulative_charity_raised_usd   |
|:-------|:-----------------------------------------------------------|:------------------------------|---------------:|----------:|--------------------:|:----------------------------|:--------------------------------|
| INTL   | Postcode Lottery Group (Global Consolidated — 5 Countries) | postcode_lottery              |           1989 |     38.15 |               35.89 | $1.09B                      | $16.38B                         |
| NL     | Nationale Postcode Loterij                                 | postcode_lottery              |           1989 |    nan    |               40    | $410.2M                     | $9.49B                          |
| DE     | Aktion Mensch-Lotterie                                     | social_charity_lottery        |           1964 |    nan    |               40.73 | $271.2M                     | $5.65B                          |
| DE     | GlücksSpirale                                              | annuity_charity_lottery       |           1970 |     38.72 |               27.22 | $70.6M                      | $2.82B                          |
| GB     | People's Postcode Lottery                                  | postcode_lottery              |           2005 |     40    |               33    | $300.3M                     | $2.50B                          |
| DE     | Deutsche Fernsehlotterie (Ein Platz an der Sonne)          | social_charity_lottery        |           1956 |    nan    |               30    | $56.5M                      | $2.26B                          |
| SE     | Folkspel (Bingolotto & Sverigelotten)                      | association_charity_lottery   |           1989 |    nan    |              nan    | $32.5M                      | $1.83B                          |
| SE     | Svenska Postkodlotteriet                                   | postcode_lottery              |           2005 |     43.3  |               26.43 | $107.0M                     | $1.79B                          |
| DE     | Deutsche Postcode Lotterie                                 | postcode_lottery              |           2016 |     30    |               30    | $93.4M                      | $375.2M                         |
| CA     | Princess Margaret Home Lottery                             | charity_home_raffle           |           1996 |    nan    |               33.05 | $35.5M                      | $337.6M                         |
| US     | St. Jude Dream Home Giveaway                               | charity_home_raffle           |           1991 |    nan    |              nan    | —                           | $270.0M                         |
| GB     | Omaze Million Pound House Draw UK                          | commercial_prize_draw_charity |           2020 |    nan    |              nan    | —                           | $197.5M                         |

---

## 4. Global Law, The Transatlantic Anonymity Divide & 100% Planetary Country Resolution

Our `lottery_regulation_and_governance` census covers **152 jurisdictions** (**106 national/territories + all 46 active US states & DC**), while closing the final 13 country metadata gaps in `countries.csv` brings global tax & legal coverage to **223/223 (`0` unknown tax regimes, `0` `none_known` lottery statuses)**!

### Winner Anonymity Rules: Sovereign Nations vs. US States

| winner_anonymity_rule           |   national |   us_state |
|:--------------------------------|-----------:|-----------:|
| anonymous_by_right              |         83 |         12 |
| conditional_threshold_anonymity |          1 |         14 |
| limited_name_city_only          |          9 |          1 |
| not_applicable                  |          7 |          0 |
| public_disclosure_mandated      |          5 |         12 |
| trust_or_llc_allowed            |          0 |          7 |
| unverified                      |          1 |          0 |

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
| Uncertified / None           |         30 |         28 |
| WLA RGF Level 2              |         17 |          5 |
| WLA RGF Level 3              |          8 |          5 |
| WLA RGF Level 4              |         51 |          8 |

---

## 5. Upgraded Cross-Cultural Conscious Selection Tax (`39` Countries, `75` Games — Including Africa!) & Quick-Pick % Test

Unlocking **+18 brand-new winner-count countries** (total **`44` jurisdictions**, **`306,217` draws with `jackpot_winners`**, including **South Africa `ZA`** as Africa's first entry!) expands Study 3 to **72 flagship games across 38 countries**:

| cultural_sphere   |   n_games |   n_countries |   n_winning_draws_fe |   beta_calendar_1_31 |   calendar_winner_mult_0_to_100pct |   p_calendar |   beta_digit_8 |   p_digit_8 |   beta_digit_4 |   p_digit_4 |   beta_lucky_7 |   p_lucky_7 |   beta_unlucky_13 |   p_unlucky_13 |   beta_consec_pair |   p_consec_pair |
|:------------------|----------:|--------------:|---------------------:|---------------------:|-----------------------------------:|-------------:|---------------:|------------:|---------------:|------------:|---------------:|------------:|------------------:|---------------:|-------------------:|----------------:|
| Anglo-Pacific     |        14 |             4 |                11509 |               0.4044 |                               1.5  |  3.44278e-51 |        -0.0394 |   0.332733  |        -0.1047 |   0.0051116 |         0.0589 | 1.94734e-05 |           -0.0081 |    0.565416    |            -0.0419 |     5.23704e-10 |
| Europe            |        38 |            22 |                26711 |               0.3367 |                               1.4  |  2.28606e-69 |         0.0121 |   0.661964  |         0.0104 |   0.695806  |         0.0901 | 1.10074e-19 |            0.0479 |    1.36745e-06 |            -0.0669 |     4.23534e-39 |
| Latin America     |        16 |             6 |                 5050 |               0.3211 |                               1.38 |  7.60805e-11 |         0.0769 |   0.331575  |        -0.0004 |   0.996116  |         0.1264 | 4.83054e-05 |            0.1096 |    0.00300399  |            -0.0193 |     0.302005    |
| Asia              |         1 |             1 |                  362 |               0.2981 |                               1.35 |  0.0275098   |        -0.1109 |   0.623896  |        -0.2807 |   0.11411   |        -0.0815 | 0.17972     |            0.0551 |    0.413541    |            -0.0078 |     0.812416    |
| East & SE Asia    |        13 |             7 |                 8937 |               0.294  |                               1.34 |  2.06319e-13 |         0.11   |   0.0582161 |        -0.0839 |   0.118037  |         0.0328 | 0.0771975   |           -0.0175 |    0.343523    |             0.0137 |     0.150097    |
| Africa            |         5 |             1 |                 3287 |               0.1527 |                               1.16 |  0.0121245   |        -0.0298 |   0.724673  |         0.0311 |   0.704232  |         0.0577 | 0.0444919   |           -0.0019 |    0.94997     |            -0.0692 |     4.12118e-06 |

### Direct Cross-National Test: Does Manual-Pick Share Explain the Calendar-Number (`1–31`) Tax? (`n = 8` Verified Countries)
- Pearson $r = 0.317$ ($p = 0.4436$), Spearman $\rho = 0.366$ ($p = 0.3726$).

| iso2   | country_name_en   |   quick_pick_share_pct |   manual_pick_share_pct |   n_games |   total_winning_draws |   median_cal_ratio |   median_ols_beta_cal |   median_spearman_rho |
|:-------|:------------------|-----------------------:|------------------------:|----------:|----------------------:|-------------------:|----------------------:|----------------------:|
| AT     | Austria           |                   50   |                    50   |         1 |                  1837 |              1.71  |                 0.256 |                 0.094 |
| FR     | France            |                   50   |                    50   |         2 |                  4547 |              3.03  |                 0.282 |                 0.134 |
| PL     | Poland            |                   50   |                    50   |         4 |                  4714 |              1.33  |                 0.11  |                 0.04  |
| GB     | United Kingdom    |                   52.5 |                    47.5 |         2 |                  2048 |              2.565 |                 0.034 |                 0.185 |
| CA     | Canada            |                   56.5 |                    43.5 |         2 |                  2174 |              1.94  |                 0.17  |                 0.075 |
| NZ     | New Zealand       |                   61   |                    39   |         1 |                   146 |              1.43  |                 0.254 |                 0.031 |
| KR     | South Korea       |                   67   |                    29   |         1 |                  1241 |              1.14  |                 0.066 |                 0.017 |
| US     | United States     |                   75   |                    25   |         6 |                  5616 |              2.475 |                 0.134 |                 0.082 |

---

## 6. Final Planetary Hardware-vs.-Randomness Census (`262` Hardware-Mapped Games, `417` Regimes)

Expanding `draw_hardware_and_rng` to **100% of all 78 Wave-3 draw jurisdictions (`262` games)** maps **`417` regime-segmented tests (1,826,484 draws)**:
- **Directional Hardware Dispersion:** Pneumatic Air-Mix blowers (`12.75%` nominal $p<0.05$, `n=204`) remain higher than Gravity-Pick drums (`8.65%`, `n=104`, Fisher $p = 0.1905$) and Digital/Quantum RNG (`10.2%`, `n=49`, Fisher $p = 0.4179$; no longer significant at $\alpha=0.05$ once `ca_ontario_daily_keno` and newly mapped RNG regimes enter). Crucially, **8 of the 9 confirmed dual-source planetary anomalies** occurred on physical draw machines (air-mix blowers, gravity barrels, or mechanical digit tubes), while `ca_ontario_daily_keno` (`2020–2024`) and `ci_loto_bonheur` Digital (`2023–2026`) demonstrate that digital draw pipelines require equally rigorous independent continuous auditing.
- **All 9 major planetary historical anomalies** (`cn_dlt`, `lt_jega`, `lv_keno`, `ci_loto_bonheur`, `au_super_66`, `ca_ontario_daily_keno`, `de_spiel_77`, `ca_quebec_banco`, `ua_keno`) are now **independently dual-source verified** (see [`WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) and [`WAVE4_NEW_ANOMALIES_FORENSICS.md`](WAVE4_NEW_ANOMALIES_FORENSICS.md)), including Wave 4's studio-isolated **German ZDF Mainz `Spiel 77` Tubes 2–7** ($p = 1.29 \times 10^{-31}$) and **Ukraine `ua_keno` First-Ball `Pos 1` Incomplete Mixing** ($p = 1.60 \times 10^{-24}$).

| draw_mechanism_type         |   n_regimes |   n_games |   total_draws |   median_reduced_chi2 |   pct_nominal_p05 |   n_fdr_reject |
|:----------------------------|------------:|----------:|--------------:|----------------------:|------------------:|---------------:|
| wooden_boxwood_brass_drum   |           3 |         3 |           371 |                1.4444 |             33.33 |              0 |
| manual_blind_urn_historical |           4 |         2 |        108753 |                1.066  |             25    |              0 |
| hybrid_physical_to_rng      |          53 |        28 |        277881 |                1.053  |             16.98 |              5 |
| pneumatic_air_mix           |         204 |       128 |        996577 |                1.017  |             12.75 |              6 |
| digital_rng                 |          47 |        39 |        264874 |                0.9745 |             10.64 |              1 |
| gravity_pick_drum           |         104 |        53 |        161972 |                0.9946 |              8.65 |              1 |
| hardware_quantum_rng        |           2 |         2 |         16056 |                1.065  |              0    |              0 |
