# Canonical Data Schema & Zenodo Codebook Blueprint (`lottery-atlas`)

> **v1.0.0 Contract Note:** This document specifies the **collector staging contract** for the 24 canonical source tables (note: section numbering reaches 25 because Table 9 `draw_statistics` is derived rather than staged). For the **exact live curated column contract** — including curated-only columns (`regime_id`, `is_primary_record`, `shared_draw_group_id`, `jackpot_winners_status`, `accounting_basis`, `is_aggregate_entity`, `is_nested_subcomponent`, `entity_type`, `event_status`, `components_sum_usd`, `capture_identity_residual_usd`, `capture_identity_status`, `supplemental_source_ids`, `draw_reconciliation_status`), all 59 `draw_statistics` columns, `ball_frequencies`, `terminaciones_statistics` (CSV + Parquet), all 5 SQL views, observed enums, and the Namibia `iso2="NA"` CSV warning — see the machine-generated **[`docs/CODEBOOK.md`](CODEBOOK.md)**.

All specialist collector agents MUST emit staged tables matching these exact schemas inside `data/staged/<agent_slug>/<table_name>.csv` (or `.parquet` for `draws`). Every raw downloaded artifact MUST be stored in `data/raw/<agent_slug>/` and registered in `data/staged/<agent_slug>/sources_manifest.csv`.

---

## Table 1: `countries`
Universe of sovereign states and key lottery jurisdictions (~200+ rows). Primary key: `iso2`.

| Column | Type | Description |
| --- | --- | --- |
| `iso2` | string | ISO 3166-1 alpha-2 uppercase (e.g., `ES`, `GB`, `US`, `JP`, `INTL` for supranational) |
| `iso3` | string | ISO 3166-1 alpha-3 uppercase |
| `country_name_en` | string | English country name |
| `country_name_es` | string | Spanish country name |
| `region` | string | UN/World Bank region (`Europe`, `Americas`, `Asia`, `Africa`, `Oceania`) |
| `subregion` | string | Subregion (e.g., `Southern Europe`, `South America`) |
| `currency_code` | string | ISO 4217 currency code (e.g., `EUR`, `USD`, `GBP`, `JPY`) |
| `has_national_lottery` | enum | `yes`, `subnational_only`, `regional_supranational`, `prohibited`, `historical_only`, `none_known` |
| `legal_status_summary` | string | Concise factual summary of legal framework |
| `first_recorded_lottery_year` | int | Earliest documented lottery in territory (nullable) |
| `modern_national_lottery_year` | int | Year current national lottery institution began (nullable) |
| `state_monopoly_model` | enum | `state_agency`, `state_owned_corp`, `single_concession`, `multi_operator_licensed`, `subnational_monopolies`, `prohibited`, `other`, `unknown` |
| `tax_regime_type` | enum | `tax_free`, `flat_withholding`, `threshold_withholding`, `progressive_income`, `mixed`, `not_applicable`, `unknown` |
| `tax_rate_top_pct` | float | Top statutory tax rate (%) on lottery winnings (0.0 if tax-free) |
| `tax_exempt_threshold_local` | float | Exempt prize threshold in local currency (nullable) |
| `tax_notes` | string | Details (e.g., Spain 20% above EUR 40,000; US 24% federal withholding up to 37% marginal + state) |
| `gdp_usd` | float | World Bank latest nominal GDP (USD) |
| `gdp_per_capita_usd` | float | World Bank latest GDP per capita (USD) |
| `population` | int | World Bank latest population |
| `macro_year` | int | Reference year for macro indicators |
| `fx_local_per_usd` | float | Local currency units per 1 USD (for normalization) |
| `fx_year` | int | Reference year for FX rate |
| `cultural_tradition_summary` | string | Key cultural role and traditions of national lotteries |
| `notable_annual_event` | string | Signature national draw/tradition (e.g., `El Gordo de Navidad`, `Nenmatsu Jumbo`) |
| `confidence_grade` | enum | `A` (official/primary), `B` (WLA/EL/academic/multi-source), `C` (secondary/encyclopedic) |
| `source_urls` | string | Pipe-separated (`|`) verified URLs |

---

## Table 2: `operators`
National, subnational flagship, and supranational lottery operators. Primary key: `operator_id`.

| Column | Type | Description |
| --- | --- | --- |
| `operator_id` | string | Canonical slug: `<iso2_lower>_<short_slug>` (e.g., `es_selae`, `uk_national_lottery`, `eu_euromillions`) |
| `iso2` | string | Primary ISO2 (`INTL` if supranational) |
| `participating_iso2` | string | Comma-separated ISO2 list for supranational or multi-jurisdiction operators |
| `operator_name` | string | English or canonical international name |
| `native_name` | string | Official local-language name |
| `founded_year` | int | Founding year |
| `status` | enum | `active`, `defunct`, `merged`, `concession_transferred` |
| `ownership_type` | enum | `state_agency`, `state_owned_enterprise`, `private_concession`, `public_private_partnership`, `charity_trust`, `interstate_consortium`, `other` |
| `regulator_name` | string | Supervising ministry or gambling authority |
| `associations` | string | Comma-separated (`WLA`, `EL`, `CIBELAE`, `APLA`, `ALA`, `NASPL`) |
| `website_url` | string | Official URL |
| `beneficiary_causes` | string | Comma-separated tags (`general_treasury`, `education`, `sports`, `health`, `culture`, `heritage`, `social_welfare`, `charity`, `infrastructure`) |
| `beneficiary_notes` | string | Factual breakdown of where proceeds go |
| `latest_fiscal_year` | int | Latest verified reporting year |
| `annual_sales_local` | float | Gross ticket sales in local currency |
| `annual_sales_currency` | string | ISO 4217 currency |
| `annual_sales_usd` | float | Gross sales in USD |
| `annual_prizes_paid_local` | float | Total prizes distributed in local currency |
| `annual_prizes_paid_usd` | float | Total prizes distributed in USD |
| `annual_good_causes_usd` | float | Net transfers to public treasury / good causes in USD |
| `overall_payout_ratio_pct` | float | Total prizes / gross sales (%) |
| `good_causes_ratio_pct` | float | Good causes / gross sales (%) |
| `source_urls` | string | Pipe-separated verified URLs |
| `notes` | string | Provenance / caveats |

---

## Table 3: `operator_financials`
Multi-year financial series per operator/country. Primary key: `(operator_id, fiscal_year)`.

| Column | Type | Description |
| --- | --- | --- |
| `operator_id` | string | FK -> `operators.operator_id` |
| `iso2` | string | Country ISO2 |
| `fiscal_year` | int | Reporting year |
| `currency_code` | string | ISO 4217 |
| `gross_sales_local` | float | Gross sales in local currency |
| `prizes_paid_local` | float | Prizes distributed in local currency |
| `good_causes_local` | float | Contributions to state/society in local currency |
| `gross_sales_usd` | float | Gross sales in USD |
| `prizes_paid_usd` | float | Prizes distributed in USD |
| `good_causes_usd` | float | Good causes in USD |
| `payout_ratio_pct` | float | Prizes / Gross sales (%) |
| `source_type` | enum | `annual_report`, `wla_compendium`, `el_statistics`, `us_census`, `regulator_report`, `ministry_finance`, `academic`, `other` |
| `source_url` | string | Direct URL |
| `notes` | string | Scope (e.g., includes/excludes sports betting or instants) |

---

## Table 4: `games`
Canonical catalogue of national and major flagship lottery games. Primary key: `game_id`.

| Column | Type | Description |
| --- | --- | --- |
| `game_id` | string | Canonical slug: `<iso2_lower>_<game_slug>` (e.g., `es_el_gordo_navidad`, `us_powerball`, `eu_euromillions`) |
| `operator_id` | string | FK -> `operators.operator_id` |
| `iso2` | string | Primary country ISO2 (`INTL` for supranational) |
| `game_name` | string | Canonical name |
| `native_name` | string | Local official name |
| `is_national_flagship` | bool | Whether this is a flagship national game |
| `mechanic_family` | enum | `matrix_draw`, `matrix_plus_bonus`, `passive_raffle_ticket`, `digits_draw`, `keno_style`, `annuity_matrix`, `regional_wheels`, `hybrid` |
| `draw_mechanism` | enum | `mechanical_air_mix`, `mechanical_gravity_pick`, `golden_drum_bombos`, `digital_rng`, `mixed_historical`, `unknown` |
| `launch_year` | int | First draw year |
| `end_year` | int | Last draw year if retired (nullable) |
| `status` | enum | `active`, `retired`, `rebranded` |
| `draw_frequency` | string | E.g. `annual`, `weekly`, `twice_weekly`, `three_times_weekly`, `daily`, `bimonthly` |
| `current_main_pick_k` | int | Number of main balls drawn (nullable for pure passive tickets) |
| `current_main_pool_n` | int | Pool size of main balls (e.g., 49, 50, 59, 69, 90) |
| `current_bonus_pick_m` | int | Number of bonus/power/star balls drawn (0 if none) |
| `current_bonus_pool_b` | int | Pool size of bonus balls (0 if none) |
| `bonus_from_same_pool` | bool | True if bonus ball is drawn without replacement from the same drum as main balls |
| `ticket_space_size` | int | Total unique ticket numbers for passive raffles (e.g., 100000 for 00000–99999) |
| `jackpot_odds_denominator` | int | Exact 1-in-X top-prize probability denominator |
| `ticket_price_local` | float | Standard play/entry cost in local currency |
| `ticket_price_currency` | string | ISO 4217 |
| `ticket_price_usd` | float | Approximate entry price in USD |
| `nominal_rtp_pct` | float | Statutory return-to-player percentage (%) |
| `jackpot_structure` | enum | `pari_mutuel_rollover`, `capped_rollover`, `fixed_prize_table`, `guaranteed_annuity`, `hybrid` |
| `record_jackpot_local` | float | Record advertised jackpot/top prize in local currency |
| `record_jackpot_currency` | string | ISO 4217 |
| `record_jackpot_usd` | float | Record jackpot in USD (at time or normalized) |
| `record_jackpot_date` | string | ISO date `YYYY-MM-DD` |
| `annual_prize_pool_usd` | float | Approximate annual total prize distribution for this game (USD) |
| `tradition_and_context` | string | Cultural, historical, and structural description |
| `source_urls` | string | Pipe-separated URLs |

---

## Table 5: `game_rule_regimes`
Exact historical rule windows per game so statistical uniformity tests NEVER pool incompatible matrices. Primary key: `regime_id`.

| Column | Type | Description |
| --- | --- | --- |
| `regime_id` | string | `<game_id>_r<NN>` (e.g., `us_powerball_r06`, `eu_euromillions_r03`) |
| `game_id` | string | FK -> `games.game_id` |
| `effective_from` | string | Inclusive start date `YYYY-MM-DD` |
| `effective_to` | string | Inclusive end date `YYYY-MM-DD` (empty/null if current) |
| `main_pick_k` | int | Main balls drawn |
| `main_pool_n` | int | Main pool size |
| `main_min_val` | int | Lowest valid main ball (usually `1`, or `0` for digits/passive) |
| `main_max_val` | int | Highest valid main ball |
| `bonus_pick_m` | int | Bonus balls drawn |
| `bonus_pool_b` | int | Bonus pool size |
| `bonus_from_same_pool` | bool | True if drawn from same drum as main balls |
| `bonus_min_val` | int | Lowest valid bonus ball |
| `bonus_max_val` | int | Highest valid bonus ball |
| `ticket_space_size` | int | For passive raffles (e.g., 66000 → 85000 → 100000 for El Gordo!) |
| `jackpot_odds_denominator` | int | Exact combinatorics for this regime |
| `ticket_price_local` | float | Price during this regime |
| `currency_code` | string | Currency |
| `change_notes` | string | What changed in this regime |
| `source_url` | string | Source URL |

---

## Table 6: `historical_timeline`
Chronological milestones, laws, traditions, and documented scandals/anomalies worldwide. Primary key: `event_id`.

| Column | Type | Description |
| --- | --- | --- |
| `event_id` | string | Deterministic slug `<year>_<iso2_lower>_<slug>` |
| `year` | int | Year (negative for BCE, e.g., `-200`) |
| `exact_date` | string | `YYYY-MM-DD` if known |
| `iso2` | string | Country ISO2 (or `INTL`) |
| `game_id` | string | Optional FK -> `games.game_id` |
| `operator_id` | string | Optional FK -> `operators.operator_id` |
| `category` | enum | `origin_foundation`, `royal_charter_law`, `cultural_tradition`, `mechanic_innovation`, `financial_milestone`, `scandal_anomaly`, `prohibition_reform`, `supranational_launch`, `modernization` |
| `title` | string | Concise headline |
| `description` | string | Rich factual summary |
| `significance_score` | int | 1 (notable) to 5 (global landmark) |
| `source_url` | string | Verification URL |
| `source_citation` | string | Bibliographic or archival citation |

---

## Table 7: `draws`
Harmonized individual historical draw outcomes across all collected games. Primary key: `draw_id`.

| Column | Type | Description |
| --- | --- | --- |
| `draw_id` | string | Deterministic `<game_id>_<YYYY-MM-DD>_<seq>` |
| `game_id` | string | FK -> `games.game_id` |
| `iso2` | string | Country ISO2 |
| `draw_date` | string | ISO date `YYYY-MM-DD` |
| `draw_year` | int | Integer year |
| `draw_number` | string | Official draw/concurso/edition identifier if provided |
| `main_numbers` | string | JSON array of integers — sorted ascending for unordered matrix/keno draws (e.g. `[4,15,23,31,42]`), or **positional draw order preserved** for ordered digits games (`Pick 2/3/4/5`, `Cash 3/4`, `4D`, `Super 66`, `Spiel 77`), or empty for pure passive tickets |
| `main_numbers_drawn_order` | string | JSON array in original draw order if known, else empty |
| `bonus_numbers` | string | JSON array of bonus/star/powerball/reintegro integers (e.g. `[7,11]`) |
| `ticket_number_str` | string | Zero-padded ticket number string for passive raffles (e.g. `"05490"`, `"79432"`) |
| `extra_label` | string | Extra metadata JSON (e.g. `{"power_play": 3, "city": "Madrid", "wheel": "Milano", "serie": 12}`) |
| `jackpot_local` | float | Advertised or realized top-tier jackpot in `jackpot_currency` (nullable; check operator/source notes for advertised vs cash-paid basis) |
| `jackpot_currency` | string | ISO 4217 (nullable) |
| `jackpot_winners` | int | Count of top-tier winners (nullable) |
| `total_prize_pool_local` | float | Total prize pool distributed in draw (nullable) |
| `source_id` | string | FK -> `sources_manifest.source_id` |

---

## Table 8: `sources_manifest`
Provenance, checksum, and licensing registry for every raw source downloaded. Primary key: `source_id`.

| Column | Type | Description |
| --- | --- | --- |
| `source_id` | string | Canonical unique source key `<agent_slug>_<short_name>` |
| `agent_slug` | string | Collecting agent identifier |
| `title` | string | Source description |
| `url` | string | Exact downloaded URL or API endpoint |
| `local_path` | string | Relative path under `data/raw/...` |
| `sha256` | string | Hex SHA-256 of raw file |
| `file_bytes` | int | File size in bytes |
| `accessed_at` | string | ISO-8601 UTC timestamp |
| `license_or_terms` | string | Explicit license (e.g. `Public Domain`, `CC0`, `CC BY 4.0`, `NY Open Data`, `MIT`, `Official Public Draw Results (Facts)`, `Unspecified`) |
| `zenodo_tier` | enum | `open_public_domain`, `open_cc`, `open_cc_by_sa`, `open_odbl`, `public_facts_only`, `needs_review` |
| `record_count` | int | Number of records extracted from this source |
| `notes` | string | Caveats or parsing notes |

---

## Table 9: `draw_statistics` (Generated by `pipeline/analysis/run_statistics.py`)
Regime-aware statistical diagnostics per `(game_id, regime_id)` with Joe (1993) exact finite-population without-replacement correction and Benjamini–Hochberg FDR control.

---

## Wave 2 Extension Tables (Tables 10–15)

### Table 10: `prize_tiers`
Complete statutory prize-tier payout tables across flagship national lotteries (`tier_id`, `game_id`, `iso2`, `tier_rank`, `tier_name`, `match_rule`, `odds_denominator`, `payout_type`, `fixed_prize_local`, `fixed_prize_usd`, `pool_share_pct`, `currency_code`, `ticket_price_local`, `notes`, `source_url`) — feeds the exact **Global Lottery Gini** (Winner-Gini & All-Ticket Gini).

### Table 11: `jackpot_records`
Global ledger of historic & national-record lottery jackpots (`record_id`, `game_id`, `iso2`, `draw_date`, `advertised_jackpot_local`, `currency_code`, `advertised_jackpot_usd`, `cash_value_usd`, `n_winning_tickets`, `payout_option`, `tax_rate_applied_pct`, `estimated_net_takehome_usd`, `winner_location`, `notes`, `source_url`).

### Table 12: `civic_projects_funded`
Geolocated public monuments, museums, universities, hospitals, bridges, Olympic venues, and social programs funded by national lotteries (`1441–2025`), with verified `lat`/`lon` coordinates.

### Table 13: `cultural_traditions_catalog`
Structured cross-cultural index of national rituals, annual super-draws, dream-book numerology systems, lucky-store pilgrimages, and number taboos across **126** jurisdictions.

### Table 14: `archival_media_manifest`
Live-harvested **Wikimedia Commons** open-license (Public Domain / CC0 / CC BY / CC BY-SA) historical engravings, tickets, drums, and civic monument photographs with full attribution and license metadata.

### Table 15: `macro_indicators_ppp`
World Bank PPP macroeconomic, income inequality (`SI.POV.GINI`), and adult/urban demographic indicators across 217 economies (`gdp_ppp_usd`, `gdp_per_capita_ppp_usd`, `ppp_conversion_factor`, `gini_index`, `adult_pop_15plus_pct`, `urban_pop_pct`).

---

## Wave 3 Flagship Extension Tables (Tables 16–21 — Completing the 20 Canonical Source Tables + Derived Statistics)

### Table 16: `state_fiscal_capture`
Comprehensive "Double-Dip / Triple-Dip" sovereign and subnational state fiscal capture ledger (`fiscal_id`, `iso2`, `jurisdiction_name`, `jurisdiction_level`, `fiscal_year`, `currency_code`, `gross_sales_usd`, `prizes_paid_usd`, `retailer_commissions_usd`, `operating_admin_costs_usd`, `direct_state_transfer_usd`, `operator_gaming_tax_usd`, `est_winner_tax_clawback_usd`, `total_state_capture_usd`, `total_state_capture_pct_sales`, `total_gov_tax_revenue_usd`, `lottery_pct_gov_tax_revenue`, `primary_beneficiary_earmark`, `earmark_breakdown_notes`, `scope_flag`, `source_url`) covering **82 sovereign nations/territories + all 45 active US lottery states**.

### Table 17: `game_profitability_economics`
Game-by-game and product-category profitability economics across **42 countries & 68 canonical operators** (`prof_id`, `game_id`, `operator_id`, `iso2`, `product_category`, `game_or_category_name`, `fiscal_year`, `currency_code`, `annual_sales_local`, `annual_sales_usd`, `share_of_operator_sales_pct`, `prizes_paid_usd`, `rtp_pct`, `gross_gaming_margin_pct`, `est_operating_and_retail_pct`, `net_state_profit_margin_pct`, `net_state_profit_usd`, `effective_post_tax_state_take_pct`, `notes`, `source_url`).

### Table 18: `draw_hardware_and_rng`
Global draw hardware, ball physics, manufacturer, and RNG migration census across **262 games & 78 jurisdictions** (`hardware_id`, `game_id`, `iso2`, `draw_mechanism_type`, `machine_manufacturer`, `machine_model`, `ball_material`, `ball_weight_grams`, `n_ball_sets_rotated`, `rng_migration_year`, `independent_audit_body`, `live_broadcast_status`, `known_hardware_changes`, `source_url`), including the UK NS&I `gb_premium_bonds` ERNIE 1–5 optical quantum QRNG benchmark.

### Table 19: `participation_and_demographics`
Cross-national adult participation, online/digital sales shares, Quick-Pick vs. manual splits, retail POS density per 100k adults, and peer-reviewed **Suits Regressivity Indices** across **78 countries** (`part_id`, `iso2`, `country_name_en`, `survey_year`, `adult_participation_annual_pct`, `weekly_regular_players_pct`, `online_digital_sales_share_pct`, `quick_pick_share_pct`, `manual_pick_share_pct`, `retail_pos_count`, `retail_pos_per_100k_adults`, `suits_regressivity_index`, `suits_source_citation`, `demographic_profile_notes`, `source_url`).

### Table 20: `ticket_price_history`
Longitudinal nominal, CPI-adjusted real 2025-USD, and **wage-minutes affordability** ticket price milestones across **99 games & 78 jurisdictions (1812–2026)** (`price_id`, `game_id`, `iso2`, `effective_year`, `effective_date`, `ticket_price_local`, `currency_code`, `ticket_price_usd_nominal`, `ticket_price_usd_2025_real`, `est_wage_minutes_to_buy`, `jackpot_odds_at_date`, `notes`, `source_url`).

### Table 21: `famous_cases_dossier`
Curated living-museum dossiers of **100 verified scandals, syndicate exploits, physical anomalies, economic natural experiments, and cultural milestones** across **29 jurisdictions** (`case_id`, `iso2`, `game_id`, `event_id`, `year`, `exact_date`, `case_category`, `forensic_class`, `title`, `headline_stat`, `financial_impact_usd`, `narrative_summary`, `statistical_or_economic_lesson`, `academic_doi_or_ref`, `source_url`), backed by live-verified academic DOIs.

---

## Wave 4 Grand Finale Tables (Tables 22–25 — Completing All 24 Canonical Source Tables + Derived Statistics)

### Table 22: `lottery_regulation_and_governance`
Global legal, governance, and player-protection census across **152 jurisdictions** (**106 sovereign/territories + all 46 active US lottery states & DC**): `reg_id`, `iso2`, `jurisdiction_name`, `jurisdiction_level`, `min_legal_age`, `winner_anonymity_rule`, `anonymity_notes`, `claim_deadline_days`, `unclaimed_prize_destination`, `online_lottery_legality`, `mandatory_player_id_or_limits`, `advertising_restriction_level`, `wla_rg_certification_level`, `regulator_name`, `key_statute_or_law`, `source_url`.

### Table 23: `unclaimed_prizes_and_payout_rules`
Audited annual expired-prize flows (`37` rows yielding a `$3.12B` mixed-vintage scenario estimate combining `uncl_agg_us_national` + non-US rows, excluding US state sub-rows; heterogeneous fiscal years, not a single-year global floor) and all-time largest permanently unclaimed tickets (`33` permanently expired + `2` active claimable records across 14 jurisdictions): `unclaimed_id`, `record_type`, `iso2`, `jurisdiction_name`, `game_id`, `operator_id`, `year_or_draw_date`, `amount_local`, `currency_code`, `amount_usd`, `pct_of_annual_prizes`, `claim_deadline_days`, `expired_funds_destination`, `payout_options_summary`, `notes`, `source_url`.

### Table 24: `macro_shock_longitudinal_panel`
Multi-decade annual national lottery sales panel (**594 audited country-years across 44 economies, `1973–2026`**) merged with World Bank real GDP growth, unemployment, CPI inflation, nominal GDP, population, and BLS CPI for exact 2025-USD deflation: `panel_id`, `iso2`, `country_name_en`, `fiscal_year`, `currency_code`, `lottery_sales_local`, `lottery_sales_usd`, `lottery_sales_real_2025_usd`, `yoy_nominal_local_growth_pct`, `scope_flag`, `accounting_basis`, `real_gdp_growth_pct`, `unemployment_rate_pct`, `cpi_inflation_pct`, `gdp_nominal_usd`, `population`, `sales_pct_gdp`, `sales_per_capita_usd`, `source_url`, `notes`.

### Table 25: `charity_and_postcode_lotteries`
Audited registry of **40 charity, postcode, class & prize-linked savings lotteries** across 14 jurisdiction codes (`INTL` + sovereign nations; `Novamedia Postcode Lotteries`, `ONCE`, `Aktion Mensch`, `Deutsche Fernsehlotterie`, `UK NS&I Premium Bonds`, `Irish Hospitals' Sweepstake`, `Australia Art Unions`, `Canada Hospital Lotteries`): `charity_lot_id`, `iso2`, `country_name_en`, `lottery_name`, `operator_group`, `lottery_model`, `founded_year`, `status`, `fiscal_year`, `currency_code`, `annual_sales_local`, `annual_sales_usd`, `rtp_pct`, `charity_share_pct`, `annual_charity_raised_usd`, `cumulative_charity_raised_usd`, `primary_beneficiaries`, `cultural_and_economic_notes`, `source_url`.



