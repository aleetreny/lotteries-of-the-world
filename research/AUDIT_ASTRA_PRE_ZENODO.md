# Lottery Atlas | Independent pre-Zenodo audit
STATUS: COMPLETE

Snapshot `121bdfbf4bd375f09c8ea8efa27407d34718639c`, 2026-12-22. The initial Git working tree was clean. All paths below are relative to the repository root. Read-only inspection uses `PYTHONPATH=. .venv/bin/python -B` and `duckdb.connect('data/db/lottery_atlas.duckdb', read_only=True)`. Only the audit report was written. Each numbered finding has one severity. Tables and examples underneath it are evidence for that finding. A pass applies only to the stated test.

## Executive decision

**Hold the proposed Zenodo deposit.** The 24 canonical tables agree across DuckDB, CSV and Parquet. All 1,812 registered files match their recorded hashes. Those checks establish which snapshot was analyzed. Several source permissions, product identities and published conclusions still fail review.

|Classification|Count|Meaning|
|---|---:|---|
|CRITICAL|19|Blocks the affected release scope.|
|MAJOR|23|Requires correction or explicit removal before deposit.|
|MINOR|1|Presentation cleanup.|
|VERIFIED PASS|10|A defined check succeeded on the audited snapshot.|

**Start with C18.** [LotteryCorner’s terms](https://www.lotterycorner.com/terms-and-conditions) require written consent for republication of its results. The registry links 1,432,073 draws to that source. Review reusable alternatives before rebuilding the full database. Nine currency rates and 223 country records also have material licensing questions. The raw tree contains 188 unregistered paths.

**Then fix event identity and rules.** Resolve 54 broken references, repeated Georgia sessions and 204 South African base-game draws attributed to a discontinued product. At least 667 rows require different pool definitions in the South African, Irish, Arizona and Portuguese windows established in C04–C05. Other boundaries remain disputed. Resolve Eurojackpot’s 153 conflicting counts before calling the recorded zeroes rollovers.

**Recompute the evidence.** The 751 stored main tests reproduce. An Argentina parsing error undermines the only adjusted bonus rejection. The Gini results need a ticket-level probability model. The selection study describes 72 games while its pooled estimates use 87. The COVID comparison uses later channel shares, Brazil's tax split conflicts with both 2024 reports, and several mechanism claims exceed the archival evidence.

[Prioritized action matrix](#10-prioritized-remediation-matrix) · [Data checks](#1-physical-and-relational-checks) · [Statistical tests](#2-distribution-tests-matrix-history-and-draw-transformations) · [Empirical studies](#3-empirical-results-and-sensitivity-tests) · [Rights and inventory](#4-provenance-rights-and-release-boundary) · [Report reconciliation](#6-report-to-data-ledger) · [Additional checks](#7-additional-adversarial-checks)

## 1. Physical and relational checks

### P01 · VERIFIED PASS · Three-way inventory and primary keys

For each table under `data/curated/`, read the CSV with a real CSV parser (gzip for draws), checked the raw header, compared Parquet names and physical DuckDB types to the database, and counted rows independently in each. Compared sums of DuckDB row hashes over all columns with CSV cast to DB types and blank strings treated as NULL. All agree. This fingerprint is a consistency check with collision risk. All listed PKs are unique and populated. Also matched derived draw_statistics (751), ball_frequencies (29,963) and terminaciones_statistics (230, DB/CSV only).

|Table|DB|Parquet|CSV|Key|ISO codes¹|
|---|---:|---:|---:|---|---:|
|countries|224|224|224|iso2|224|
|operators|275|275|275|operator_id|145|
|operator_financials|1,146|1,146|1,146|operator_id, fiscal_year|64|
|games|582|582|582|game_id|122|
|game_rule_regimes|796|796|796|regime_id|—|
|historical_timeline|469|469|469|event_id|113|
|draws|3,008,348|3,008,348|3,008,348|draw_id|120|
|sources_manifest|1,812|1,812|1,812|source_id|—|
|prize_tiers|707|707|707|tier_id|68|
|jackpot_records|192|192|192|record_id|63|
|civic_projects_funded|193|193|193|project_id|97|
|cultural_traditions_catalog|190|190|190|tradition_id|126|
|archival_media_manifest|343|343|343|media_id|89|
|macro_indicators_ppp|217|217|217|iso2|217|
|state_fiscal_capture|127|127|127|fiscal_id|82|
|game_profitability_economics|225|225|225|prof_id|42|
|draw_hardware_and_rng|262|262|262|hardware_id|78|
|participation_and_demographics|78|78|78|part_id|78|
|ticket_price_history|336|336|336|price_id|78|
|famous_cases_dossier|100|100|100|case_id|29|
|lottery_regulation_and_governance|152|152|152|reg_id|106|
|unclaimed_prizes_and_payout_rules|72|72|72|unclaimed_id|22|
|macro_shock_longitudinal_panel|594|594|594|panel_id|44|
|charity_and_postcode_lotteries|40|40|40|charity_lot_id|14|

¹ Distinct nonempty values, including INTL where present. Read literal NA with keep_default_na=False. Namibia survives in countries (NA/NAM) and macro_indicators_ppp (Gini 59.1, 2015).

### C01 · CRITICAL · False zero-orphan certificate

`README.md:7`, `research/DATA_COMPLETENESS_AUDIT.md:34–58`, `pipeline/validate.py:40–75`. Checked each populated iso2, operator_id, game_id (including related_game_id), regime_id, source_id and event_id against its parent, plus tokenized operators.participating_iso2. **54 broken references across 54 records**, including the explicitly exempt benchmark. Other populated references pass. Reproduce each by substituting the child, key and parent into `SELECT t.key, count(*) FROM child t ANTI JOIN parent p ON p.key=t.key WHERE trim(t.key) <> '' GROUP BY 1`.

- historical_timeline → operators, 35. be_national_lottery 2, tr_milli_piyango 3, in_kerala_lottery 2, au_the_lott 6, us_mega_millions 10, za_national_lottery 6, br_caixa 6.
- historical_timeline → games, 17. it_lotto 9, jp_takarakuji 2, one each of vn_mega_6_45, at_lotto_6_45, cn_super_lotto, ph_grand_lotto_6_55, nz_lotto, cn_double_color_ball.
- macro_indicators_ppp → countries, JG/CHI aggregate. draw_hardware_and_rng → games, gb_premium_bonds. Give aggregates and benchmarks an explicit entity type or separate lookup. Do not assign JG to one island. Resolve aliases against dated operator/game evidence or preserve original labels with null FKs. Generate constraints/tests for all tables and fail validation on violations. Cross-border winner locations legitimately differ from INTL game codes.

### M01 · MAJOR · Ambiguous schema contract

`pipeline/schema.py:SCHEMAS` exactly matches 21/24 column lists. The ordered staging prefix matches in all 24. Added fields are operators.is_aggregate_entity, operator_financials.accounting_basis and .is_aggregate_entity, draws.regime_id. DuckDB has zero table constraints. Dates are strings and draws.jackpot_winners is DOUBLE despite integer conversion. Declare a separate typed curated schema, null policy, conditional required keys, domains and declared analytical keys. Have `pipeline/validate.py` raise on any failed check, including absent raw paths and unexpected duplicates. It currently writes a report and can exit successfully with failures.

### P02 · VERIFIED PASS · Draw coverage, parseability and bounds

All 3,008,348 draw IDs match the game+regime join and a nonempty source ID. 573 games, 120 codes, all 215 calendar years from 1812-12-18 to 2026-12-22. No invalid dates, year mismatches, inverted or intersecting same-game intervals, or draws outside their inclusive recorded interval. No invalid/empty JSON arrays among nonblank main, bonus and ordered arrays (JSON validity, nonempty integer-list syntax, INT[] conversion and null element checks). Every row has main or ticket. Ordered and main multisets agree where both present. No populated main/bonus minimum or maximum violated recorded bounds where those bounds exist. All populated main arrays have bounds. The 76 unbounded bonus arrays in hr_loto_7_r01 are an exception to test coverage (C07). All nonblank extra_label values pass json_valid. No negative money, sales, count or prize fields, invalid latitude/longitude, nonfinite numeric fields or observed RTP outside (0,100]. Negative BCE years, coordinates, Suits indices and negative economic growth/inflation are meaningful. All 193 civic rows have both coordinates. These checks cannot authenticate the specified rules or underlying source claims.

### C02 · CRITICAL · Georgia duplicate sessions contaminate draw counts and inference

`data/raw/agent_w3_global_draws_deepening_a/us_lc/ga_cash4_{evening,night}.json` and `data/curated/draws.parquet`. Joining w3a_ga_cash4_eve to w3a_ga_cash4_ngt on draw_date, 5,867/9,481 dates have identical ordered four digits. **5,823/5,842** in 2001–2016, versus 0.584 expected matches for independent uniform sessions. Both archives give 7716 on 2001-01-01. The secondary deduplication at `pipeline/transform/build_database.py:737–749` preserves distinct session labels. Quarantine the overlapping series until an independent dated official session schedule and outcomes identify which labels are valid. Recompute the 29,353-row game and all dependent summaries. Do not delete every equal result.

Across all games, grouping by (game_id, draw_date, draw_number) gives 534,722 repeated groups with 740,717 excess rows including blank numbers, 8,791 groups with 9,762 excess for populated numbers (11 games, led by sk_loto 4,702 and fr_loto 1,886). Grouping instead by game/date/main/bonus/ticket gives 10,147 groups, 21,946 excess. Adding draw_number and extra_label yields zero repeated groups. In particular Virginia Cash Pop accounts for 13,233 same-day excess outcomes, but its source `data/raw/agent_w2_americas_draws_expansion/us_official/va_cashpop_40.txt` shows distinct four-minute slots. Preserve wheel, time, order and session identifiers as a tested event key.

### M02 · MAJOR · Bonus conflicts and missing components

`SELECT draw_id FROM draws JOIN game_rule_regimes USING (game_id,regime_id) WHERE bonus_from_same_pool AND list_has_any(try_cast(main_numbers AS INT[]),try_cast(bonus_numbers AS INT[]))` returns **18**. ch_swiss_lotto_1979-12-15_1 and 17 uz_super_lotto draws from 2022-01-06 through 2022-11-14. Recheck the separate-drum flag, position and extraction. Quarantine disputed values. No within-main repeats in conventional matrix or keno games. The 3,103 repeated mx_gana_gato draws accord with its independent grid cells.

Using coalesce(len(try_cast(bonus_numbers AS INT[])),0) <> coalesce(bonus_pick_m,0) gives **1,817** discrepancies. ar_loto_plus_r02 1,272, es_bonoloto_r02 285, do_leidsa_loto_mas_r02 149, hr_loto_7_r01 76, il_lotto_r05/r09 24/3, ca_ontario_megadice 3, us_ri_wild_money 2, es_lototurf_r02 2 (three entries), vn_vietlott_power_655 1. Mixed drums explain why 344 equal values inside bonus lists cannot all be called invalid. Model component roles, missing versus inapplicable values and bounds separately.

### M03 · MAJOR · Dates require evidence and event status

`draws JOIN games USING(game_id) WHERE draw_year < launch_year OR draw_year > end_year` gives 366 pe_gana_diario draws in 2004 and 52 pe_kabala in 1997 before catalogued launch. 4,833 rows with extra_label LIKE '%date_derived%' across five Hungarian games carry inferred dates. Retain source week and precision and exclude ambiguous boundary dates. `historical_timeline.event_id=w4_2028_no_norsk_tipping_retail_terminal_phaseout` and `famous_cases_dossier.case_id=w4_case_2028_no_norsk_tipping_retail_terminal_phaseout` are scheduled for 2028-01-01. Separate planned events and correct the README timeline end or filter it. Calendar dates checked separately for games, regimes, timeline, jackpots, prices, cases and draws.

### C03 · CRITICAL · Winner observations have incompatible missingness semantics

`data/curated/draws.parquet` contains 306,217 numeric observations, 44 codes, 131 games, 198,108 zeros and 108,109 positives. All are integral. Seven games have zero observed rollovers among recorded winners. kr_lotto_645 1,241 positives and 14 nulls, jp_mini_loto 1,418, no_extra 799, ph_2d_ez2 and ph_3d_swertres 462 each, ph_4d_lotto 66 and pr_loteria_tradicional 1. A fixed-prize or high-volume game can legitimately have no zeros. Korea draw 1 in `data/raw/agent_apac_draws/kr/smok95_lotto645_all.json` has an empty top division and populated lower tiers. Verify the 14 nulls against rollover notices before imputing anything. Conversely, in `data/raw/agent_w2_apac_africa_expansion/jp/mkmode_NUMBERS{3,4}_ALL.csv` both games have exactly 162 consecutive opening observations with all winner counts and sales zero but positive prize amounts, ending 1996-06-11. Treat these 324 zeros as unresolved missingness until confirmed. The maximum, cn_csl_pl5_2024-01-17_1 with 5,966 winners on 55555, and jp_numbers_3_1998-11-30_1 with 1,957 on 111 merit source and units checks, not automatic truncation. Publish winner definition, observation window and explicit rollover verification per source. Recalculate affected denominators.

### M04 · MAJOR · Fiscal identity holds only to reporting precision and assumed zeroes

`data/curated/state_fiscal_capture.csv`. 127 totals but only **26** rows with all three inputs. Six of those differ by a cent at two-decimal precision. With NULLs treated as zero the maximum absolute error is $0.01 to cents, ten differences (fr_national_2024, es_national_2024, de_national_2025, gb_national_2026, pt_national_2024, fi_national_2025, nl_national_2025, sk_national_2024, si_national_2024, lv_national_2024). Maximum capture/sales discrepancy 0.00005 pp. Distinguish statutory zero, unknown, embedded tax and partial total, and reconcile in original currency before rounding. Report unrounded margins. For fr_fdj_france_portfolio_2024, multiplying displayed margin by sales misses published profit by $1,190,618.51, within two-decimal percentage rounding.

### P03 · VERIFIED PASS · Published margin checks

`game_profitability_economics` has 222 paired values equal to round(100 − rtp_pct, 2) and 222 comparable effective/net margins with zero inversions. Three rows lack paired evidence. No capture percentage exceeds 100. This validates arithmetic only.

## 2. Distribution tests, matrix history and draw transformations

### P04 · VERIFIED PASS · Reproduction across every tested game

Read all draws in batches by initial game letter. Re-ran `pipeline/analysis/run_statistics.py:40–434` functions with the database regimes in memory, without invoking the DB-writing main. Matched every stored pre-BH field of all 751 results, and found zero differences via EXCEPT ALL over 29,963 ball rows and 230 ending rows. Independently reconstructed BH by reverse cumulative minimum of sorted p × family size / rank. Maximum absolute q error 1.11×10⁻¹⁶, zero decision differences. Main family 728 ball/digit tests (539 games) + 23 passive games, 70 nominal and 13 BH rejections. Bonus family 116, five nominal and one BH rejection. No passive/digit double test. Tests use 2,982,823 + 23,360 = **3,006,183** observations.

For a uniform k-subset from N, the count covariance on the sum-zero contrast space scales multinomial variance by (N−k)/(N−1). Joe multiplier (N−1)/(N−k), df N−1, single-ball variance np(1−p) at p=k/N, sum mean k(min+max)/2, variance k(N²−1)(N−k)/[12(N−1)], expected adjacent pairs k(k−1)/N and lag intersection mean k²/N, variance k²(N−k)²/[N²(N−1)] are correct under independent uniform draws. For iid digits, variance nk(1/N)(1−1/N) and no finite-population adjustment are appropriate. The odd fraction counts support correctly. The low-half statistic includes the midpoint. These formulas require the specified sampling designs.

### C04 · CRITICAL · Five South African regime changes demonstrably missing

`data/curated/game_rule_regimes.csv`, `games.csv`, `draws.parquet`, `prize_tiers.csv`. The [Nedbank lottery rules transition](https://private.nedbank.co.za/content/nedbank/za/en/personal/bank/digital-banking/needs/buy/lottery-faqs.html) specifies 1 June 2026, 6/52 and 5/50 + 1/16. The two base games’ rank-1 prize notes already describe those rules. The database continues 6/58 for za_lotto_r03, za_lotto_plus_1_r03, za_lotto_plus_2_r02 and bonus 1/20 for za_powerball_r02 and za_powerball_plus_r02. **290 draws** (58 per game) from 2026-06-02/03 onward have maxima 52 for all three LOTTO games and 16 for both PowerBall bonus series. Example SQL below. Verify precise last/first draws against operator rule notices including Plus, split all five, change current odds to 20,358,520 and 33,900,160 where applicable, rerun uniformity, bonus, Study 3, fatigue and all downstream outputs. The no-out-of-range result in P02 misses shrinkages.

```sql
SELECT game_id, regime_id, count(*), min(draw_date),
       max(list_max(try_cast(main_numbers AS INT[]))),
       max(list_max(try_cast(bonus_numbers AS INT[])))
FROM draws WHERE draw_date >= '2026-06-01'
AND (game_id LIKE 'za_lotto%' OR game_id LIKE 'za_powerball%')
GROUP BY 1,2
```

### C05 · CRITICAL · Additional pool boundaries and bonus design require quarantine

For each tested non-digit regime with contiguous recorded support, scanned chronological prefixes and suffixes for impossible-looking missing end ranges. For a prespecified interval of n independent draws the probability of avoiding d specified values would be [C(N−d,k)/C(N,k)]ⁿ. Listed boundaries maximize a search statistic and are **diagnostic only**. Never use them as legal start dates. These high-priority candidates require rule-book corroboration or suspension of the affected estimates.

|Regime|Observed segment|Declared vs observed|−log10 fixed-window probability|
|---|---|---|---:|
|us_ne_pick_5_r01|first 204 through 2001-09-22|38 vs ≤35|38.61|
|be_lotto_r01|first 273 through 1983-04-23|42 vs ≤40|37.04|
|pt_totoloto_r01|first 152 through 1988-02-27|49 vs ≤45|35.68|
|uz_super_lotto_r01|all 107 bonuses|same 40 vs ≤20, 17 overlaps|32.21|
|us_il_lotto_r04|first 132 through 1999-04-21|52 vs ≤48|29.02|
|us_az_the_pick_r05|last 85 from 2026-06-08|44 vs ≤40|22.49|
|jm_svl_lotto_r01|all 159|39 vs ≤38|11.54|
|mt_super_5_plus_r01|first 43 through 2025-07-04|49 vs ≤45|8.31|
|py_mega_pozo / chance / revancha r01|last 22 / 22 / 21|40 vs ≤36|6.48 / 6.48 / 6.19|
|ie_lotto_r05|last 47 from 2026-09-05|47 vs ≤45|5.62|

The observed cut points above are distinct from verified boundaries. The [Irish National Lottery notice of 1 September 2026](https://www.lottery.ie/news/press-releases/change-is-coming) confirms the final 47-ball draw on 2 September and 45 balls starting **5 September 2026**. All 47 subsequent draws in ie_lotto_r05 require a 6/45 regime (8,145,060 combinations). [Arizona Lottery’s prior game](https://www.arizonalottery.com/draw-games/the-pick-old/) and [current rules](https://www.arizonalottery.com/draw-games/the-pick/how-to-play/) establish a 14 June 2026 transition to 6/40 (3,838,380). The first affected draw is **15 June**, with 82 rows through 21 December. The 8, 10 and 13 June draws also happen to fit 6/40 but belong to the preceding period. The affected game is The Pick, distinct from the Arizona Fantasy 5 rejection. Capture the official notices as dated sources and update game, ticket, odds, price and test inputs. See C17 for a separate discontinued game.

Two more reversals of the initial support assumptions are documented.

- **Portugal.** [Santa Casa’s historical account](https://diadopai.jogossantacasa.pt/Content/images/uploadedImages/content/pjmc/gc/cont/5730/RC2008.pdf#page=8) records 6/45 → 6/47 → 6/49. [Portaria 833/87](https://diariodarepublica.pt/dr/detalhe/portaria/833-1987-496093) makes 47 effective for the first contest of 1988, and [Portaria 836/88](https://diariodarepublica.pt/dr/detalhe/portaria/836-1988-401899) continues it for 1989. In pt_totoloto_r01, **143 rows through 1987 and 105 in 1988–89** are misassigned to 6/49. The first stored new-format draw is 01/1988 on 1988-01-02. The first bonus above 45 occurs on Jan 16 and the first main on Mar 5. For [Portaria 1116/89 art. 13](https://dgsl.pt/legislacao/portaria_1116-89/artigo/13), the [official commencement clause](https://files.diariodarepublica.pt/1s/1989/12/29900/56505662.pdf#page=13) leaves implementation to a separate notice. Obtain that notice before dating the 49-ball period. The first observed main above 47 is 1990-05-26.
- **Belgium.** [The operator’s anniversary timeline](https://www.loterie-nationale.be/content/dam/opp/corporate/grants/articles/2023/roularta-magazine/good-causes-article-roularta-magazine-fr-v2.pdf#page=6) dates 40→42 to 30 April 1984, whereas be_lotto_1983-04-30_1 already contains 41. **17** results before the published boundary contain main or bonus values above 40. Require contemporary rule and draw evidence. Neither imposing the retrospective date nor treating the entire early series as 6/42 is defensible without reconciliation.

### C06 · CRITICAL · Canadian ticket probabilities and lag statistics

`pipeline/analysis/run_statistics.py:61–89,198–211` correctly isolates the unrestricted suffix in ca_western_extra and ca_atlantic_tag. All 5,147 and 4,064 observed leading digits are 1–6. [WCLC rules](https://www.wclc.com/display-on/display-on-downloads/lotto-facts-2026.htm#page=34) and [Atlantic Lottery TAG](https://mobile.alc.ca/content/alc/en/our-games/lotto/tag.html) imply current spaces **6,000,000 and 600,000**, against 10,000,000 and 1,000,000 in regimes. Verify historic windows and fix games, regimes and tickets. Test the restricted leading digit separately if full coverage is claimed.

The lag branch rereads raw main_numbers instead of the transformed draws. For ca_western_lightning_lotto_r01 this compares five balls to a six-ball expectation. Using the same 943 chronological draws and the actual union, mean overlap **0.747346**, expected 36/49, z **+0.511**, replacing 0.5435 and **−7.720**. The suffix-only observed lag means for Western Extra and TAG should be 2.1912 and 1.6901, versus 2.7254 and 2.2237 for full tickets. Index transformed sets by draw ID. For same-day records use actual times and wheel IDs. Sorting text draw_id at :199 mixes Italian wheels and can rank 10 before 2. Rebuild the 24/573 nominal lag count. Do not equate failure to reject with independence.

### M05 · MAJOR · Stratified moments and exclusion reporting

- jp_bingo_5_r01. All 501 draws contain one item per five-number block. Main df 8×4=32, multiplier 1 and 5⁸=390,625 outcomes pass. Lines 176–211 still use an unstratified 8/40 model. Sum SD must be √(8×2)=4 (observed 4.015, published theoretical 29.575), expected adjacent pairs 7/25=0.28 (published 1.4), lag variance 8×0.2×0.8=1.28 at mean 1.6. Use design-specific moments.
- ru_russian_lotto_r01. GROUP BY len(try_cast(main_numbers AS INT[])) gives lengths 85/86/87/88/89 with counts 1/161/138/32/7. Only 161/339 kept, exclusions reported as zero because :120 counts range losses after the length filter. Document stopping rules. Do not condition on final length without a justified sampling model.
- Of 2,165 observations outside all tests, 178 are the above, 39 are in three small regimes of otherwise tested games (fi_lotto_r04 15, nz_lotto_powerball_r04 8, pe_la_tinka_r01 16), and 1,948 belong to 11 entirely untested games. hu_joker has 1,668 numeric tickets but no array, nl_staatsloterij has 202 prefixed tickets such as AS 82428. Nine small games have 78 rows (bm_lucky_pick 10, pr_loteria_tradicional 1, az_loto_6_40 8, bo_lonabol_loteria 17, mt_super_5 8, mt_lotto 10, mx_sorteo_gordo_navidad 10, mx_sorteo_magno 4 and cy_lotto 10). Explain eligibility and parse validated positional domains. Regime IDs ending _all_terminaciones are analytical labels. es_el_nino, th_glo_lottery and es_el_gordo_navidad pool 3, 2 and 4 source regimes. Prove equivalent ending probabilities by regime or split. The passive lag column at :421 stores the number of repeated ticket values. Rename it. The docstring's last-two-digit analysis is absent.

### C07 · CRITICAL · The sole bonus discovery depends on the source

`ar_loto_plus_r02` has 167 zeroes among 378 recorded bonus values, p=8.05×10⁻¹⁰¹, q=9.34×10⁻⁹⁹. GROUP BY source_id gives **155/228** zeroes for w3a_ar_loto_plus_2017_2024 versus **12/150** for w2_ar_loto_trad_lg. Other modalities have no recorded bonus. Audit original result slips and missing-value defaults in `pipeline/collectors/agent_w3_global_draws_deepening_a/`. Suspend this finding pending reconciliation. At `run_statistics.py:227–275`, modal length, observed extrema and observed duplicates choose the null. hr_loto_7_r01 even tests a 1/39 bonus where metadata says 0/0. it_superenalotto_r02 combines same-pool Jolly and independent SuperStar. do_leidsa_loto_mas_r02 uses a single 1/12 column, excluding two-component rows. Spanish Reintegro isolation and horse exclusion are sensible only with verified positions. Preserve per-drum inputs and explicit inclusion counts.

I confirmed an extraction error in the original collector. In `pipeline/collectors/agent_w3_global_draws_deepening_a/03_download_latam_deep.py:299–303,320–322`, the pattern `NRO\s+PLUS\s+(\d)` consumes only the first digit. [The actual upstream page for 3533](https://www.quini-6-resultados.com.ar/loto/lotoresultados.aspx?sorteo=3533) prints 02. [Contemporaneous reporting](https://argentina.as.com/actualidad/resultados-telekino-quini-6-y-loto-hoy-ganadores-y-numeros-premiados-8-de-enero-n/) gives 2 as well. All six traditional numbers match but `ar_loto_plus_2023-01-07_tradicional` stores [0]. The archived JSON is already parsed. There are 50/50 zeroes in 2023 H1 among populated bonus rows. Match a whole numeric token, validate 0–9 after conversion, preserve source pages and re-extract all 228 cases. Some zeroes are legitimate. No blanket substitution can reconstruct this column.

The SQL condition `bonus_pool_b>0 AND bonus_pool_b<>bonus_max_val-bonus_min_val+1` on draws joined to game_rule_regimes covers 13,870 draws in five Spanish regimes (es_bonoloto_r02, es_el_gordo_primitiva_r01, es_la_primitiva_r02/r03 and es_lototurf_r02). A single interval cannot encode these components. No first-position overlaps with mains in the four non-horse regimes or it_superenalotto_r02. The latter has 252 second-position overlaps, consistent with a separate SuperStar. The two three-value Lototurf arrays [5,11,1] and [1,2,2] are on 2020-12-04 and 2021-12-05. Check tied horses and original field order before extracting Reintegro.

### M06 · MAJOR · Calibration, dependence and multiplicity

42 main and eight bonus tests have per-cell expectation <5 (e.g. py_mega_pozo_r01, 31×6/40=4.65). The covariance correction is exact under its null, the chi-square survival probability is asymptotic. Replace “exact p” with the correct qualifier and calibrate sparse cases using the declared design. Derive replacement from rules rather than all(len(set(...))==k). Position pooling can conceal compensating digit biases. Report position tests and their multiplicity separately. The two BH families exclude 728 sum, 573 lag and many post-selected windows. Predefine families, account for shared draws, and publish adjusted sensitivity tests.

Grouping all games by count and sum(hash(draw_date,main_numbers,bonus_numbers,ticket_number_str)) identifies four groups with identical 31-date histories. bm/kn/vi_pay_day, lc/dm_super_6, vi/bb/sx/kn_super_lotto, vi/kn_lucky_pick. Exact DISTINCT date/outcome comparison leaves **124 of 341** rows. Link shared regional events to participating markets, count once for inferential weighting and verify whether these are genuinely common draws or duplicated source feeds.

### P05 · VERIFIED PASS · Staged draw conflict screen

Across `data/staged/*/draws.*`, 87,974 draw IDs repeat (88,395 excess). No conflicting populated dates, sorted main multisets, ordered bonus arrays or numeric winner counts within those groups. Each repeated ID involves multiple source IDs. This does not resolve session aliases like C02. Retain all contributing source IDs when coalescing.

## 3. Empirical results and sensitivity tests

### P06 · VERIFIED PASS · Reproduction of the derived files

I replayed `pipeline/analysis/{run_novel_studies,run_wave3_studies,run_wave4_studies,generate_findings_report}.py` against read-only DuckDB. Intercepted DataFrame.to_csv and Path.write_text in memory. All four Markdown reports match line for line (193, 380, 212, 268 lines respectively) and all 12 CSVs in `data/curated/` match with relative tolerance 10⁻⁸ and absolute floor 10⁻¹⁰⁰ after serializing and parsing both sides. Counts are 102 Ginis, 109 game histories, 10 snapshots, 72 per-game and six sphere estimates, 62 haircut groups, seven product groups, seven hardware groups, 99 price summaries, 25 COVID rows, ten GFC rows and eight quick-pick matches. Hard-coded text survives this test unchanged. The following independent checks identify where it fails.

### C08 · CRITICAL · “Exact” Ginis mix mutually incompatible bets

`pipeline/analysis/run_novel_studies.py:17–127` and `research/NOVEL_EMPIRICAL_STUDIES.md:9–63`. For every game computed G = Σᵢⱼ wᵢwⱼ |vᵢ−vⱼ| / (2 Σᵢ wᵢvᵢ), wᵢ ∝ 1/oddsᵢ, using fixed amounts or normalized shares divided by probability. All 102 winner and all-ticket results agree to displayed precision. No current hit probability >1 and no use of the partial-share fallback. Adding losing tickets at zero gives 1−H+HG exactly for disjoint prizes.

The probability spaces fail that condition. Inspect `SELECT game_id,tier_rank,match_rule FROM prize_tiers WHERE game_id IN ('gh_national_weekly','ci_loto_bonheur_5_90','pr_pega_2','pr_pega_3','pr_pega_4','be_pick_3','ua_loto_triyka','nl_staatsloterij')`. Selecting one versus five numbers, or straight versus box bets with different repetition patterns, defines different tickets. The “skip” comment does not stop these fixed tables. Check additive prizes for mx_sorteo_mayor, br_loteria_federal and pa_loteria_nacional_billetes. Of 73 share tables, 13 sum below 99% before normalization, including ie_lotto 79.6% and ar_quini_6 83%. NL loses three of eight rows with missing odds. Distinguish rollover reserves from missing tiers. Pari-mutuel conditional means also omit variation in actual payouts. The other 29 tables use fixed amounts. Across 65 codes, 25 of the 102 games lack the flagship flag. Split by ticket type, date and stake, require exhaustive disjoint outcomes or a joint distribution, reject invalid H instead of clipping it, and label modeled payout inequality. Publish exclusions and uncertainty.

### M07 · MAJOR · Scope and precision in jackpot fatigue

`run_novel_studies.py:129–205` (same directory) selects **604 regimes in 396 games**, versus 455 in `NOVEL_EMPIRICAL_STUDIES.md:67`. Reproduce with `game_rule_regimes r JOIN games g USING(game_id) WHERE r.jackpot_odds_denominator>100 AND g.mechanic_family NOT IN ('keno_style','digits_draw')`. Includes 40 passive, six hybrid and three wheel regimes. Earliest start 1726-04-04. First/last directions 78 harder, 14 easier, 17 unchanged reproduce. No test establishes player backlash. The checkpoint samples change from 29 games in 1960 to 387 in 2026. A latest-within-year record does not ensure active status at year end.

`jackpot_fatigue_panel.csv` prints `<NA>/<NA>` for es_el_gordo_navidad and es_el_nino and a same-pool +1/59 on gb_lotto because scalar identity with True fails. Use explicit nullable Boolean conversion. In `games` and `game_rule_regimes` no_extra's denominator **95,615,237,915,961,104** determines all six snapshot maxima from 2000 onward. C(75,18)=95,615,237,915,961,100 while C(75,47)=314,632,333,323,113,038,800. Neither expression establishes the actual bingo win condition. Verify ticket geometry, prize event and exact integer parsing before inclusion. Publish comparable cohorts and exposure dates and rebuild after C04–C06.

### C09 · CRITICAL · Study 3 has two samples and mixes regimes in per-game inference

`run_novel_studies.py:206–383`, `research/NOVEL_EMPIRICAL_STUDIES.md:128–166` and `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:171–183`. The 72 games (38 codes) contribute 178,196 draws, 55,808 positive and 122,388 zero. Only 69 sharing ratios and 68 conditional regressions are estimable. Missing coefficients are pe_la_tinka, ph_super_lotto_649, bg_toto_6_42 and za_lotto_plus_2. The max-N filter admits **549 N=34 rows** in il_lotto. **33 games / 79,439 rows** pool multiple regimes, including 53,103 zeros. The per-game Spearman, group means and conditional regressions have no regime controls. The 2,470 ar_quini_6 rows include 325 with zero treated as a calendar day. Check 1 ≤ x ≤ 31. The high-number comparison requires at least three >31 when k=6 or 7. The 70% jackpot-availability rule changes both controls and sample. Suppressed exceptions can hide fits. Report n per fit, exclusions, jackpot timing and comparable specifications by regime.

The FE loop uses a fresh N≥35 sample without per-game eligibility checks, yielding **87 games / 55,856 winning observations** after singleton removal. The extra 15 are ar_brinco, ca_lottario, co_baloto, co_baloto_revancha, eu_eurojackpot, hr_loto_6, hr_loto_7, mk_loto_7_37, mx_melate, mx_revancha, mx_revanchita, pe_kabala, ph_grand_lotto_655, ph_ultra_lotto_658, tr_sayisal_loto. “Asia” is Israel only, “Africa” is South Africa only and INTL is assigned to Europe. Publish the exact maps and sample ledger. Positive-winner conditioning selects on the outcome. Include explicit rollover validation (C03), jackpot exposure and ticket volume, model zero probability separately and check all-draw count regressions. exp(β) compares fitted geometric means at extremes, sometimes outside feasible support. It cannot measure a causal monetary tax.

### M08 · MAJOR · Within coefficients reproduce, reported HC3 omits absorbed leverage

For each retained cell (game × regime × year, n≥2), let X and y be the demeaned regressors and log winners. Demeaning gives the correct slope. Full dummy-variable HC3 requires hᵢ=1/n_cell + xᵢ′(X′X)⁻¹xᵢ. The published fit omits 1/n_cell. I recomputed the sandwich with squared residuals divided by (1−hᵢ)². A separate sensitivity uses statsmodels cluster by game on the within design with Student t reference and its default small-sample adjustment.

|Sphere|Games|Rows|Cells|Calendar β|Published SE|Full HC3 SE|Game cluster p|
|---|---:|---:|---:|---:|---:|---:|---:|
|Africa|5|3,287|50|.1527|.06087|.06146|.16067|
|Anglo-Pacific|14|11,509|379|.4044|.02687|.02755|.00111|
|Asia|1|362|18|.2981|.13523|.14186|undefined|
|East & SE Asia|13|8,937|183|.2940|.04003|.04069|.02303|
|Europe|38|26,711|776|.3367|.01913|.01950|.00384|
|Latin America|16|5,050|161|.3211|.04933|.05005|.00688|

Small cluster counts make these sensitivity values fragile. For East & SE Asia the full HC3 digit-8 and digit-4 p-values are .06213 and .12328. Neither coefficient alone tests β₈−β₄. Test that contrast with its covariance, handle multiple comparisons, investigate serial correlation and publish uncertainty. C04 affects four of the five ZA product definitions in these fits. Only za_lotto, za_lotto_plus_1 and za_powerball have numeric counts after the transition. The last populated za_lotto_plus_2 count is dated 2026-05-30.

### M09 · MAJOR · Study 4 is ecological and assumes top-rate taxation of every prize

`pipeline/transform/build_database.py:1080–1184` and `run_novel_studies.py:386–450`. For all 26 gross economies, Pearson −.537 (.00469) and Spearman −.491 (.01092) reproduce. For 21 pure economies, −.505 (.01941) and −.310 (.17073), then −.648 (.00150) and −.638 (.00187) under the top-rate scenario. Gini years 2016–24 are matched to fiscal years 2023–26. Ten positive top rates. Multiplying aggregate RTP by 1−top_rate ignores exemptions, thresholds and progressive rates. Label it a scenario and compute a tier-weighted estimate only with sufficient evidence. Cross-country associations cannot establish household incidence. For 44 pure economies, PPP spend/capita ρ=.568 (p=.000058) and sales/GDP ρ=.044 (p=.7782) reproduce. Remove “completely income-invariant” at line 173. Non-rejection supplies no equivalence bound. Haircuts use 191/192 rows, 40 with multiple winning tickets. Separate total jackpot, net per ticket, tax, cash discount and split, and pair maxima by record ID.

### M10 · MAJOR · Macro panel, inference and scope

`pipeline/analysis/run_wave4_studies.py:34–168` and `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:9–18`. 594 observations, 44 economies and 54 distinct years. US 52, CA 45, CN 37, JP 33, KR 32, AU 26 and GB 24 confirmed. Inflation correction 100[(100+g)/(100+π)−1] and consecutive unemployment differences are correct. Ten real-growth observations exceed |60| before complete-case filtering. Publish them and show untrimmed sensitivity. A four-observation rule permits gaps.

I reconstructed the panel from the table and reproduced the within estimates. Columns below show coefficient, published-method cluster SE and normal-reference p, then sensitivity p from explicit country dummies, statsmodels finite-sample cluster correction including their rank, and t with G−1 df. Cluster adjustments for nested fixed effects are convention-dependent. Specify the convention.

|Model and regressor|β|SE|p|Sensitivity p|
|---|---:|---:|---:|---:|
|496 rows, 31 economies, 1974–2026 GDP|1.32985|.24851|8.7351×10⁻⁸|.0000140|
|2009|7.84315|2.12762|.0002275|.00123|
|2020|−1.30215|2.57889|.61361|.62856|
|2021|−2.57677|3.01358|.39252|.41439|
|324 rows, 24 economies, **1981**–2019 GDP|.91746|.35274|.00930|.01990|
|Δ unemployment|−.81937|.42665|.05480|.07758|

Use scientific notation instead of p=0.0. The first model includes 165 blended and 135 GGR observations. The pre-2020 sample includes 112 blended and 88 GGR. Finland switches accounting basis and Austria switches scope. Restricting to pure gross turnover and reapplying eligibility leaves 316/18 rows/economies and a **+1.65** COVID coefficient (within clustered t p=.654), versus −1.30. The 207/14 pre-period yields Δ unemployment −1.034 (p=.225). These are descriptive growth slopes. Calendar indicators capture all common shocks in those years. Check common-year dependence, country influence and revisions. The 2009 descriptive n=10, median +1.07% real, −2.87% GDP and 70% positive are correct. Rebound median +5.47% reproduces for the available 2021 sample.

### C10 · CRITICAL · Post-event digital covariate and incorrect COVID membership

`run_wave4_studies.py:116–149` and `WAVE4_GRAND_FINALE_SYNTHESIS.md:18`. 25 event rows, 16 pure (median −.14%) and nine blended (−7.87%). HK −39.18% is marked pure. Only 17 have digital shares, measured in **2022 (1), 2023 (1), 2024 (15)**. Verify with `SELECT survey_year,count(*) FROM participation_and_demographics JOIN 'data/curated/wave4_covid_2020_shock_comparison.csv' USING(iso2) WHERE participation_and_demographics.online_digital_sales_share_pct IS NOT NULL GROUP BY 1`. Pearson .076 (.7705), Spearman −.011 (.9665). At ≥35 vs <25 the medians are +.72 (7) vs −1.82 (6), one-sided U p=.5822.

At the changed 20% threshold the six pure high observations include Belgium −1.01% (omitted in prose). Low after excluding Taiwan is **Ireland +4.23%, Spain −18.94%, China −26.25%**. Italy has a null share. The reported medians +2.35 and −18.94 reproduce despite the wrong list. Including TW moves the low median to −7.35. No lockdown measure or pre-event channel data identify the proposed mechanism. Withdraw causal attribution and use independently prespecified pre-2020 measures or describe a retrospective comparison.

### M11 · MAJOR · Expiry, charities and quick picks

`run_wave4_studies.py:171–289` and `WAVE4_GRAND_FINALE_SYNTHESIS.md:69–113,171–184`. Of 37 annual records only 24 have dollars. The national US 2013–17 audit entry contributes $2.04B and mentions $2.89B in notes. Seventeen non-US amounts total $1,081,584,894.46. Thus $3.12B–3.97B is a mixed-vintage scenario, not an annual lower bound. Naively summing the column gets $3,522,972,046.95 by also counting $401,387,152.49 in US states. Keep 35 notable ticket records ($1,189,564,907.74 in recorded amounts) separate. Group by record_type, iso2 and unclaimed_id and publish a dated aggregation flag. The nine complete deadline pairs include US states, ρ=−.624, p=.0727. Avoid a causal claim. Use tie-aware permutation inference as a sensitivity check.

The one-sided U tests reproduce for RTP (8 charities vs 29 gross economies, 39.36 vs 60.00, p=.00080) and charity/direct transfers (16 vs 61, 33.02 vs 17.07, p=.00020). Difference **15.95 pp**, not 13. Different samples, exclusion of direct rates outside (0,80], inclusion of GGR denominators and related operators preclude the stated funding mechanism. Match units, scope and years, cluster by owner/country and report two-sided intervals. Of 40 rows, summing cumulative charity gives $44.781B. Retaining clot_intl_novamedia_group while excluding its five national Novamedia rows gives **$30.568B**. Removing only INTL gives $28.396B. Encode the hierarchy, periods and currency basis. Principal protection in savings products is not prize RTP. The donor ranking and household displacement argument require separate evidence.

Nine Quick-Pick records, eight overlaps (TW absent). Pearson .317 (.4436) and Spearman .366 (.3726) match manual share vs median conditional slope. KR 67% quick + 29% manual leaves 4 pp. Preserve other categories. Survey timing, different game counts, few observations and estimated outcomes make this exploratory.

### M12 · MAJOR · Hardware definitions change across reports

`pipeline/analysis/run_wave3_studies.py:169–298`. 417 matched tests, 255 games, 74 codes and 1,826,484 observations. Of 13 BH rejections six are pneumatic, five hybrid, one digital and one gravity. Pneumatic 26/204 vs gravity 9/104 gives U p=.25913 and Fisher p=.19052. The Wave 3 effective digital comparator (47 plain + eight post-transition hybrid) has 5/55, U p=.32956 and Fisher p=.31590. Wave 4 line 201 uses 47 plain + two quantum and zero hybrids, 5/49, Fisher p=.41789. Both arithmetic results hold. The comparison changes estimand. Regimes sharing a game or machine are dependent. Separate migration-spanning periods using exact dates and model game/manufacturer clustering, selection into the registry and test power before attributing bias to equipment. A hardware label cannot identify what caused a distributional deviation.

### M13 · MAJOR · Fiscal and category aggregation

`pipeline/analysis/run_wave3_studies.py:35–166,310–390`. The 82 national entries total $104,399,322,565.21 across 2022–26 (51 pure, 20 blended, 11 GGR). us_national_2024 equals the sum of all 45 states, **$29,657,386,000**. Never add the two. The 45 state tax denominators sum to $1,414,144,648,000, giving 2.097%, while 2.01% correctly uses all 50 states (independently verified under C19). Capture vs income Gini n=39 yields r=−.107 (.5178) and ρ=−.174 (.2886). Tax dependence vs PPP GDP n=81 yields ρ=.157 (.1628). PPP income vs online share n=26 gives .357 (.07378) from **27** populated shares. All eight recorded Suits values are negative (−.420 to −.100). This does not establish universal regressivity.

Filtering only portfolio_aggregate fails within-category nesting. `SELECT operator_id,fiscal_year,sum(share_of_operator_sales_pct) FROM game_profitability_economics WHERE product_category<>'portfolio_aggregate' GROUP BY 1,2 HAVING sum(share_of_operator_sales_pct)>100.1` identifies co_loterias_departamentales 2024 at 117.62%. co_loteria_boyaca_2024 adds $38.887M sales and $8.485M profit already in co_dept_lotteries_2024. Record parent IDs, choose a single nonoverlapping level per year and reconcile to operator totals. Use actual rows for latest ticket prices (sorted tail(1)). Pandas groupby.last can combine non-null values from different dates.

## 4. Provenance, rights and release boundary

### P07 · VERIFIED PASS · Byte verification and canonical URL screen

Checked every `sources_manifest` record and every regular file in `data/raw/` with SHA-256, file size and path set difference. 1,812 distinct registered paths, 1,748 distinct hashes, 1,543 URL values, 31 agent slugs, 2,464,572,129 registered bytes. All hashes and sizes agree. No absent/zero-byte files or blank license, access-time or source ID fields. Dates run 2026-12-22 11:22:17–16:16:09 UTC by tier, with public_facts_only extending to **16:16:10**. Gzip reads, JSON parsing for .json/.json.gz, ZIP/XLSX CRC checks and PDF signatures found no failures. No vertex or grounding string in canonical source_url, source_urls, url or image_url columns. The three local:// records (w4_anomalies_stats_audit_json, w4_hardware_dispersion_crosscheck, w4_secondary_verification_logs) are local outputs.

|Registry tier|Entries|Reported record_count sum|PDFs|Draw rows|Distinct draw source IDs|
|---|---:|---:|---:|---:|---:|
|public_facts_only|1,202|2,820,242|190|2,705,679|688|
|open_cc|428|366,540|12|215,772|70|
|open_public_domain|182|112,827|64|86,897|8|
|needs_review|0|0|0|0|0|

Counts of input records are heterogeneous, with 132 zero counts. To reproduce the rightmost columns use `SELECT zenodo_tier,count(*),count(DISTINCT source_id) FROM draws JOIN sources_manifest USING(source_id) GROUP BY 1`.

### C11 · CRITICAL · 188 unregistered files and missing source linkage

The full raw tree has 2,000 files. **188 unmatched paths, 124,999,834 bytes, 187 distinct hashes**, ten matching registered bytes. `agent_w4_macro_longitudinal_recession_panel` alone has 124 (122,892,432 bytes, 35 PDFs, 71 HTML, nine JSON, four XLS, four XLSX, one ZIP). Its `pipeline/collectors/agent_w4_macro_longitudinal_recession_panel/build_macro_shock_panel.py:1354–1597` registers a selection. The other 64 comprise 40 apparent local logs/indexes, 17 zero-entry LotteryGuru responses, one 100-entry Malaysia extract, Thai HTML, a PDF and four compressed JSONs. These contain BE 138 draws, ZA 1,245 draw objects, NZ 104 draws and MW 120 entries from 12/17 pages. Do not equate every unmatched file with an omitted draw. A full local inventory follows. Register actual downloads and retrieval outcomes, associate duplicates with canonical hashes, distinguish diagnostics from inputs, and segregate internal logs. Do not invent missing URLs or retrieval times. Require a zero unexplained path difference in CI.

For other tables a URL alone frequently cannot be joined to exact bytes. As a diagnostic I split HTTP(S) tokens at whitespace, pipe, semicolon, quote or closing bracket and stripped trailing punctuation. Rows with at least one exact registry URL include 12/193 civic projects, 12/100 cases, 94/469 timeline, 247/796 regimes, 402/707 tiers, 537/594 panel rows and 0/217 PPP rows. API families, parameter variations and aliases may explain this. Add a table/key/field → source_id + page/selector crosswalk including every coalesced source. Keep a field-level distinction between verbatim, extracted, calculated and editorial data.

### C12 · CRITICAL · Hashed error pages and unstable retrieval code

`sources_manifest.source_id` w2_6_singaporepools_4d, w2_6_singaporepools_toto, w3_4_singapore_pools and w4_7_020_lb_lldj_loto_rules contain “Page not found” HTML titles. Reacquire or mark unresolved and quarantine unsupported claims. Require expected content, nonempty parsed rows and coverage before success. `rg -n 'vertexaisearch|grounding-api-redirect' pipeline/collectors` identifies agent_w3_game_profitability/{fetch_reports,fetch_reports_batch2,fetch_reports_batch3,build_game_profitability}.py and agent_w4_unclaimed_and_charity_postcodes/build_tables.py. Separate endpoint literals from cleanup checks, persist stable publisher URLs and final response metadata, and test fresh retrieval without cached redirects. The manifest includes 214 LotteryCorner terms entries alone and derived local results. “Verbatim raw primary” is false.

### C13 · CRITICAL · No blanket CC BY clearance

This is a release-risk screen. A hashed file or label does not demonstrate a grant. `SELECT sha256,string_agg(source_id,',') FROM sources_manifest GROUP BY 1 HAVING count(DISTINCT zenodo_tier)>1` finds **seven** conflicts involving w3_ie_rnl_ar_2025, w3_jp_soumu_system, w4_7_007_co_datos_loterias_sales_2024, w3_nz_lotto_ir_2425, w3_it_adm_libro_blu_2024, w3_ca_olg_ar_2425 and w3_za_nlc_ar_2024. The public-domain category includes w3_ca_lq_ar_2425, w3_ca_olg_ar_2425, w3_us_ca_acfr_2024 and w46_nsandi_ar_2024_25 (the last explicitly OGL/Crown). Review by hash, jurisdiction and intended asset. [17 USC §105](https://www.law.cornell.edu/uscode/text/17/105) addresses US federal government works. It supplies no blanket state or foreign waiver. Even factual extraction may involve qualifying database rights under [EU Directive 96/9/EC, art. 7](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A01996L0009-20190606#page=4). Check terms and database rights source by source, especially bulk commercial mirrors. Move doubtful records to needs_review. No independent worldwide terms clearance is established by this audit.

|Disposition|Release rule|
|---|---|
|Core candidates|Original code with explicit software terms, codebook, validated aggregate results, independent factual fields and verified PD/CC0 inputs. For CC BY preserve supplied attribution, source, license, notices and modification history per [CC BY 4.0 §3](https://creativecommons.org/licenses/by/4.0/legalcode.en). Maintain third-party MIT notices where applicable and verify that the grant covers the data as well as software. Pin repository inputs to commits.|
|Separate or exclude|267 terms strings contain BY-SA, including mixed Commons entries. Check copied descriptions, translations, summaries and adapted databases. Shared adaptations require applicable compatible terms under [CC BY-SA 4.0 §§3–4](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en). Mere aggregation does not automatically relicense unrelated material. Preserve older license versions. Keep protected expression outside a blanket CC BY package.|
|Exclude until cleared|All data/raw by default including 266 registered PDFs, mirrored pages, downloaded spreadsheets, API dumps, third-party abstracts, media, unreviewed facts-only bulk extracts, undetermined terms, error pages, local logs and 188 unmatched files. Include safe pointers, acquisition dates and hashes where permissible. Rebuild published DuckDB, CSV, Parquet, docs, embedded examples and derived views from the same allowlist. Inspect collector literals for copied text too.|

### M14 · MAJOR · Media cannot be advertised as cleared for embedding

`data/curated/archival_media_manifest.csv` contains 343 unique file titles/URLs, 173 BY-SA, 43 BY without SA, 97 public domain, 29 CC0 and one “No restrictions” (media_us_1867_harpers_weekly_lottery). All credit strings populated. 29 PD entries lack license_url. The oldest year is **1558**, media_w4_nl_oude_kerk_amsterdam_lottery_ticket. Two author strings include HTML (media_w4_gb_1753_sloane_british_museum_voucher and media_w4_hu_1910s_budapest_vaci_street_vendor). Escape markup. Retain descriptive file-page links, revision, authorship, rights basis, actual license version and edits per [Commons reuse guidance](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia). Verify freedom-of-panorama and other restrictions where relevant. Prefer a separately checked factual index with original captions. Do not bundle image or thumbnail bytes by default.

### M15 · MAJOR · Release metadata and clean-room reproduction

`CITATION.cff` exists (0.1.0-dev), `.zenodo.json` exists (0.1.0-draft). Both list CC BY 4.0, 2026-12-22 and the same author. `README.md` promises MIT code. No repository LICENSE, CODEBOOK.md, DATACARD.md, dependency lock or installation specification. Align versions, actual publication date, creator details, repository URL, identifiers and package contents. Add explicit code and data grants, third-party notices, access/exclusion log, checksums, codebook, data limitations and environment lock. These filenames are recommendations. [Zenodo requires a license field](https://help.zenodo.org/docs/deposit/describe-records/licenses/) and allows more than one license.

`.gitignore` excludes raw, staged, DB, Parquet, compressed draws and the virtual environment. README commands start from missing inputs in a clean clone. Provide a pinned rebuild path from safe inputs plus a separate retrieval recipe for restricted sources. Verify checksums on an isolated fresh install before release. Do not deposit this internal audit as a substitute for cleaned outputs.

<details>
<summary>C11 inventory of every unregistered path relative to data/raw, with SHA-256</summary>

Local index classification uses filename patterns. “Review” includes discovery requests, unused downloads and candidates for source mapping. Alias IDs identify registered byte matches.

|Path|Bytes|SHA-256|Disposition|
|---|---:|---|---|
|agent_africa_mena_draws/_parsed_source_counts.json|1782|93af30fd009883a42a4e04c5358fc0f3c215f7c7f1c43d632c37d349c029b1bd|Local index candidate|
|agent_africa_mena_draws/_raw_download_index.json|20867|b2f1bb3f4e995e67d7a26975a10a0f110b8c98d057dfb4c992717570b70ef6ea|Local index candidate|
|agent_apac_draws/download_log.json|24151|96ff096ae0036f8272af3552d6971e6e3c25e3fe8f8b56214dac835feb74dc5e|Local index candidate|
|agent_apac_draws/download_log_tw.json|2026|74e857b3943668637976b6931d9c7cbe981bd41ea0c49a2014d7be48c7779acc|Local index candidate|
|agent_europe_draws/_download_meta.json|28772|9649e5b762eed4e7fd51a2ff14b41431504caba79ae25c0fcb3a45b6ff9c16c6|Local index candidate|
|agent_history_culture/academic/_manifest_entries.json|3231|ef547d2bff22cb2e2037283afc69e4d1b07617b7c2be4f87d6eb48358ad6771e|Local index candidate|
|agent_history_culture/historical/_manifest_entries.json|7570|2187a2882973ac7976a9b7917281ae253d924e7c2a708d5a07f621ef2770020a|Local index candidate|
|agent_north_america/_download_registry.json|27951|315f6ae2b6d3f84e0a7466fbfa2fa6fe878d25778dc188789d66488c5584c4eb|Local index candidate|
|agent_w2_americas_draws_expansion/latam/_registry_latam.json|18893|e8410f8295a85172765864b5d4b920d96b003f7c6565461e8b09f1c4d64b5fa5|Local index candidate|
|agent_w2_americas_draws_expansion/us_archives/_registry_us_archives.json|10438|6fa4c42ad4928e4edb68027261b38caf1514a5305abb74ff16b912ec1cadcd9e|Local index candidate|
|agent_w2_americas_draws_expansion/us_official/_registry_us_official.json|18077|08a6469bc6d9c70c265f4e069267aa2e7d22c93f9ddaa2447290d1d7d888de13|Local index candidate|
|agent_w2_apac_africa_expansion/direct_manifest.json|20134|59e686b6c79da47439f9ffcd0faa803cfa391f053be225efa01d27adbc1acc7d|Local index candidate|
|agent_w2_apac_africa_expansion/lotteryguru/az_meqa_5_36.json|216|9d3cf939d1b73d5dc8717333fac82552fbe24cc10dbd4df0b67e56f940c79a06|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ci_loto_bonheur_5_90.json|231|57ef2056325a8117fbefb24527e6ede106fa2bdf05f2f67de2f74c284a09e343|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/cy_lotto.json|200|673a53e6c0d3dc3f8a27d1d61cd6e02e9d34c649fe7f705d690740778cdff77c|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ma_loto_6_49.json|203|5328cbb7773109ab0abf66667156b5c102b0cc785095497153a21357a42c6dd5|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/mt_lotto.json|199|2bfec07140ae60e4a4e9d57c7960751e3b5f56b556003b1dd6e5a776f3fe821d|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/mt_super_5.json|205|0472c4b3ba2ccf29d2a351a09e8df3b71e79ec1425517807e5670cd8adb42345|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/my_da_ma_cai_1plus3d.json|224|5ef02aa79675f4e6f2a3d655ae77b80c012452bcf76a3a3f666cdaec19acbb88|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/my_magnum_4d_catchup.json|222|fa246c4f919d3487e194a42effe90ecc87dc1944d85caae84ebcf14e72ddb56c|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/my_sports_toto_4d.json|53593|0d16705f56d82172a7e42430b48e26632a2873624b83d9a874435d4d2bbaa7f1|Review|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_club_master.json|236|33115c8014bdf976f304cc01a9f60d59378ba598f1dba33d67204fd3a4f5c2ea|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_diamond.json|224|7b5eaf38b67ffb5fcf14584d7c35e5fa3f7f251e6af6dcf56356b86938f45d8c|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_gold.json|215|64094dd0b04a8b5ba09c5169b544724436febcf097799dd8dd0d0b441fe266c2|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_national.json|227|f8a07fce7f3175fe9d4fbfda28729a4483ae256c3e0e61518523d8969ba5778c|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_royal.json|218|083325c63fd51db0496c2d5c14c151642e684994524cc4e0ed1e7de0ff19f5ad|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_super.json|218|5c6926517cfe4d2e8d6b62564228fb6737ed7186c8cc3165031dbb6733d2db5e|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ng_baba_vag.json|212|353727af11c122f2912c4e7da2d5f52d7d9f2cbb53c01438e7ae865ded8196eb|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ru_gosloto_4_20.json|225|b0ed87623654cd9f79d1ec6e67446f2de99621eed7ecadcc21cc5dbfde7c1213|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru/ru_sportloto_7_49.json|227|dbd30697a90164175239e3bcafff1ee521031a2ebfafa65c364a3205914d9ef1|Empty result|
|agent_w2_apac_africa_expansion/lotteryguru_manifest.json|19525|a83f35a8b2f2545be81f76b2b8a5ebd816873f017f1a9aa434dc439f21a83dcc|Local index candidate|
|agent_w2_apac_africa_expansion/lottolyzer_manifest.json|6436|6dd21b21d6aed76888276ca3bd31babf291fe22080670df8893bbf3792f79a2e|Local index candidate|
|agent_w2_apac_africa_expansion/official_alt_manifest.json|5335|05d770e673cb574d6509df99cb06aaf763dca927284293165cbfa4b73a579aa3|Local index candidate|
|agent_w2_apac_africa_expansion/th/myhora_result_2569.html|440673|eba7f40e47b6807212cab60297bca412f012ad229409872a4875bc1977801393|Review|
|agent_w2_europe_draws_expansion/_download_meta.json|17567|30501eb6d253e291891da0ff8db94da53a6d1adbf77fa1ad19c40af8917ef60f|Local index candidate|
|agent_w2_prize_structure_and_jackpots/_fetched_index.json|42714|57f7a19c4bb7bfc4da5b5ed8b4e46b3abd356f1a9066c8214a6fa9040fae3427|Local index candidate|
|agent_w3_global_draws_deepening_a/_registry_latam_deep.json|5886|913177de0d77e9ca322cad9dc02276c38c1e3318d2915a0cbde06efcd56cc2e8|Local index candidate|
|agent_w3_global_draws_deepening_a/_registry_tx_canada.json|34464|32b804719f7180d99fcc4806b0b4f40f3a79b8523e64a609ffc26f8ff1272566|Local index candidate|
|agent_w3_global_draws_deepening_a/_registry_us_lc.json|38781|38b9c2e717814f16947bb1e7abf9a9e73367414825ef6063f833bd51577db50a|Local index candidate|
|agent_w3_global_draws_deepening_b/_meta_tier1.json|24998|19b5c91371fd3082006790521d5cd8f5d5cc55e382f39c65953a4497656154c3|Local index candidate|
|agent_w3_global_draws_deepening_b/_meta_tier2.json|18544|b543e068749bdff0f48c1085fe86a06fc336aabac32fa38a76e56bd1e143ee25|Local index candidate|
|agent_w3_participation_channels_prices/_fetched_index.json|31815|aca89788dbd905664b03b68345f99f0c48f43187e15d883e97e6e779d6215e61|Local index candidate|
|agent_w4_all_50_us_states_complete/_registry_us_w4.json|92074|54c47a43cbaeb9fa30c0c42821d0504e8e5aa465aabee3d9c55dcc647102ae2f|Local index candidate|
|agent_w4_complete_hardware_participation_prices/wave4_secondary_verification_batch1.json|5454|c6a91a4e4d0a89080a3e5d9d5f4783f26ada79931cafd2b01c00c3a699f53ea7|Local index candidate|
|agent_w4_macro_longitudinal_recession_panel/at_oebag_gb_2024.pdf|8014521|7e786d515d370fe2810b4531ff6d33d53922bd1adb6419d263e8b974456d1fa3|Review|
|agent_w4_macro_longitudinal_recession_panel/au_qgso_ags_index.html|91651|dc0cff92de14f6f32b2efd4dd00bc2ce70f64bacb304102f704115ca4b07f891|Review|
|agent_w4_macro_longitudinal_recession_panel/au_qgso_total_turnover_1975_2025.xlsx|15373|7a7e976cde6ac7ee36c3d8991850fd1b665fdb61249f516cce31d68f9da8edc1|Review|
|agent_w4_macro_longitudinal_recession_panel/be_nationale_loterij_ar_2020.pdf|3051555|2ea5e75db9968bc4225568d1e1b27fd434da12ee6a6d1515b314ff8fb94d89d6|Review|
|agent_w4_macro_longitudinal_recession_panel/bls_CUUR0000SA0_2016_2025.json|10773|ca4b95eae438faf2f045436114a098c5c8dc684ab16ff4e7b02122d0df394dca|Review|
|agent_w4_macro_longitudinal_recession_panel/ca_statcan_36100107_hfce.zip|1497769|01243388cda53ffb6b0824a64310a6c96a824036b67fecd14118e3d0932fbfd5|Review|
|agent_w4_macro_longitudinal_recession_panel/ch_gespa_home.html|90464|7f67d99f45f20210cde4d4e801847bbaa583b8a5571bdc10c153a26fb52a6ac6|Review|
|agent_w4_macro_longitudinal_recession_panel/ch_gespa_rechenschaftsbericht_2024.pdf|439195|83e4174f0a937115a5339d0f4ecfdd21beaf53e9231872a56195e5ea22226f72|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_fs_Tabulka_se_souhrnnymi_udaji_k_dani_z_hazardnich_her_za_rok_2-13.xlsx|26440|c36c7b5fc0af35981acf3695889076b2cdcac28ddd3da4ac3034c2ba54427a50|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_fs_hazard_2017_2024.html|57820|b6bd0d7fed028e4fd2701a6c0a2b94083548875834c46809b946fe9424f3f3f1|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_loterii_2006.html|221280|5c59f00afc72e8343b0400c403966f34103f9f41cc574053063b4f69fb6bdcd0|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_loterii_2012.html|248190|785085607222d64a9ac5e08a829da193407310d0cc1bbd85c29d265eb9e2e429|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_loterii_2014.html|285728|84d447bf0dc8a2f569989bf4af05717861c4e7bd1f82e5b0648a72c58d518b6f|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2005.html|195629|9490fcfdabde71348a1757ca94057f5217bae24ab75d2d90c263597ae68954fb|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2007.html|219507|1ea17f9fe05367cded0627c265e2cedd28582c38fe8a59c09b8ec3996786c626|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2009.html|243800|00d3a337ab1f9a23ff233eaf6682ad230c881e9e5629c737cdb2452546793330|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2011.html|265087|6bd30cbdc3b5793754ae374c0d5f0de53c24df01153b5e5f2a8ad5761e7e8881|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2013.html|256497|31b745b252435fbd9c0b1d2453bb0bd47ca81c290ee9608e266b542cff2836c2|Review|
|agent_w4_macro_longitudinal_recession_panel/cz_mfcr_results_2015.html|295413|73f18c8991928e83105d9c796a8b5473c6961487c15097cf9848e4921d5840b7|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_home.html|90229|dbacc984a255bb690173539ccbddcc5b9b35c9f266c58b3ca9dafc38187c649e|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_jahresreport_2018.pdf|821384|3b03c3e37aed506f9cdb4e6cd783fe3210947c9b88ffd119a1762094ba6e7549|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_jahresreport_2019.pdf|980146|b79ee9f6963bfba76e5d9ded5f306ad97d3314bc15399aaa483baf1aadcad563|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_jahresreport_2021.pdf|1047917|6e3e69d6032b8de968e39ebead9596a587c99f1e7e116afa1940a09210b3a01a|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_jahresreport_2022.pdf|1795608|e58703f7f53d95d105c33d76d67dceb989b46702b95376fa782b6cdfa1bacab3|Review|
|agent_w4_macro_longitudinal_recession_panel/de_ggl_jahresreports_index.html|77350|2fbdee544f5147ca3f2c7a3118fbc276064052493f73a39882b7b3b2a2f4bb93|Review|
|agent_w4_macro_longitudinal_recession_panel/dk_danske_spil_csr_2011.pdf|136733|39049467936e58acba40150f982f82ff829aa55cdfe9614cd2a7bc1c4af0a880|Review|
|agent_w4_macro_longitudinal_recession_panel/dk_spillemyndigheden_spilmarkedet_2025.pdf|392163|11b1a5c7810b6e4687dafcd91f1cfaac69464d9ffa959e3c792e8b2774279917|Review|
|agent_w4_macro_longitudinal_recession_panel/ee_eestiloto_reports.html|2149|98c0eec6e276bcd4ebb83a7b86c5040930be73b28f355e0d069b87c925bcb0da|Alias of w4_7_013_ee_keno_rules|
|agent_w4_macro_longitudinal_recession_panel/es_cejuego_pub_index.html|127739|a41db01e72864becc62a979394f663c24d7f3114c3f12f71397c9b28dc6cc60d|Review|
|agent_w4_macro_longitudinal_recession_panel/es_dgoj_2855.html|50125|a9b5bdf9dd8bc04e1e7941bceb081979172f109c3a8eafa5b5337e17d55a1b98|Review|
|agent_w4_macro_longitudinal_recession_panel/eurostat_nama_10_co3_p3_CP0943_meur.json|5287|f14e2b4229a19ce794cc960cf1c48fadcc6c6c0a5395c5bd85a42fba2492b342|Review|
|agent_w4_macro_longitudinal_recession_panel/eurostat_nama_10_co3_p3_CP0943_mnac.json|5309|4518ec9f71aff164c37004058dc5bb261fae4000dcd17ca385272ae27894e38b|Review|
|agent_w4_macro_longitudinal_recession_panel/fi_veikkaus_ar_2016.pdf|2518798|8a963befd28d33bb84097d4988747c055435f97e63e90c2df0f5226f21e0da47|Review|
|agent_w4_macro_longitudinal_recession_panel/fi_veikkaus_ar_2024.pdf|7107557|b16adeee3d1b1654c1784fb383fce8f5236f1dfe541f8f1870a14b30ddc40f24|Alias of w3_fi_veikkaus_ar_2024|
|agent_w4_macro_longitudinal_recession_panel/fi_veikkaus_en_home.html|90241|c8a7993f5b72663dacdf3597e63ffb6bf541045f6804ebf0921544fed65bdcb1|Alias of w3_4_veikkaus_group|
|agent_w4_macro_longitudinal_recession_panel/fi_veikkaus_key_figures.html|95461|49a05374f40d3c24142d8b3a1aee39dfc0e4ff740a17cf108f926b2b880cd23b|Review|
|agent_w4_macro_longitudinal_recession_panel/fi_veikkaus_vuosiraporttiarkisto.html|385186|abccef9c1b29a07f7b4b2543ca8a304d8080cd4343f73dce20d041a8cdcdab19|Review|
|agent_w4_macro_longitudinal_recession_panel/fr_fdj_integrated_2024.pdf|5187557|77707105f7d57077eb2ecef0f3457c5b64e15635e9c036261b2f71593c577c92|Alias of agent_w2_global_financials_ppp_fdj_integrated_2024, w3_fr_fdj_integrated_2024|
|agent_w4_macro_longitudinal_recession_panel/fr_fdj_pr_2019.pdf|269595|4b143f2d10cc3315bafc8db830033a37eec475292045cc2463033c33747b6c60|Alias of agent_w2_global_financials_ppp_fdj_pr_2019|
|agent_w4_macro_longitudinal_recession_panel/fr_fdj_pr_2023.pdf|274054|8d1fdb943b15db8b3e25fbba1ff53ac3cbda85e819bc999bce8ebba33d62d033|Alias of agent_w2_global_financials_ppp_fdj_pr_2023|
|agent_w4_macro_longitudinal_recession_panel/gb_dgnl_ar_1994_95.pdf|1535631|3ccb2e9caf70fd6e48893b0d1fb62d0a2ce9e5f5fd54919749f7ef428cc284a2|Review|
|agent_w4_macro_longitudinal_recession_panel/gb_dgnl_ar_1996_97.pdf|5655402|40d35e94453a496a8eb7c6e1501918e42f85285e510c5bec921f54d291b1d942|Review|
|agent_w4_macro_longitudinal_recession_panel/gb_nlc_ar_2010_11.pdf|954026|bcf693d2e5fbf4e901859e8aa6f251a97d0f90d0ada34f87ac8ebd13839f64c8|Review|
|agent_w4_macro_longitudinal_recession_panel/gr_opap_ar_index.html|48311|d16a983e2f980de0327b6bf30b81b3af8ed9f3422c31d93bb712f7af1425c627|Review|
|agent_w4_macro_longitudinal_recession_panel/hk_hkjc_ar_index.html|236355|16c234947c193f5498946210f777b51e9b16ecf7c63b888f9ce38da1d5bf9f0c|Review|
|agent_w4_macro_longitudinal_recession_panel/hu_sz_ar_2017.pdf|2090340|8b4a0b12e1b47165293d910944e7ae955863f376db4055912cfb95728f38cfe9|Review|
|agent_w4_macro_longitudinal_recession_panel/hu_sz_eves_beszamolok.html|38552|ce02316db523cb76896cc813a1740f5914360c23edf35159da14e1e9378b186f|Alias of w4_7_017_hu_szerencsejatek_reports_list|
|agent_w4_macro_longitudinal_recession_panel/hu_sz_gazdalkodas.html|34891|f440bff8c691486af37c50e5f24c4fd1d0ce1b8ebbd22b431b5e47a21ba3de81|Alias of w4_7_016_hu_szerencsejatek_fin_page|
|agent_w4_macro_longitudinal_recession_panel/hu_sz_jelenteseink.html|42057|699aaa2c40721c38f1521f6890876641c7a2c2855627e4af60623c96c86e89b3|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_lb2021_page2.html|95943|9fca21baefb5a55dbc263979091f5fa77d935e19ff01530846a8da2fe3c4efa8|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_lb2023_page.html|95230|bba5886f79fb58b148bff3846f00a9d6e5bb06f7afb138e51d36d91614910ee3|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_libro_blu_2007.pdf|2963091|acbee7592d5e7f95c739c2ed594f390493462d826b60555e82cfe611669c5f31|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_libro_blu_2009.pdf|3527573|4b08779a887f1c7b307d323f284349d8ce46d9cf97eb606d1f400b7c7f7732bc|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_libro_blu_2012.pdf|5922434|4671fe51b02d0c7382e463aee3b5e29bf754067fb638f5dfabdf35da3def78f6|Review|
|agent_w4_macro_longitudinal_recession_panel/it_adm_libro_blu_2020_relazione.pdf|20899247|b5ce57cf8ffd71f5d42802c715ef8a01ff459b20096c53b60089b920350f8f59|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_kashikapedia_takarakuji.html|467061|2852863b9f5adfb61abdb4c61eacb48266e45876fb2ba168a6f0980de89db0a0|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000547711.pdf|106961|d5f21217c09ec79e69f53636f1f5e1f9ebb4453410d6f2df4b10ddf75f19f181|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000583736.pdf|1286300|f1fea4613405fb50188e7c1fa82f27f233395458d3f2fab9dc7bdbd541d686ef|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000588106.pdf|1220492|3358f7d7a789e2e2b1b50ea5e6647d1bb602d012ad34395c2c5c3fd6ef12d37d|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000588107.pdf|202214|76b1b6ee8bcaa7f33a4dc95d090c733b1e23cdcda703b36bbbdd6f23dcde416e|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000588126.pdf|75177|9a95ef852d1da661e4776c154010372a1888ec9ad4868795c0cf1c7f57732d2b|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000588130.pdf|175846|e7b5ed9c54d6b16d6f853da850a2538c84861373c3bed370c2a0e054ac63b02c|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_000598530.pdf|867111|9825fe2dfbef12c1bbfd2176704e69b43984403857e482f248c2d6a5a895ac74|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_soumu_takarakuji_index.html|57030|312993f8ebd40574a90ac4587ede2cd48da22248a6ea0220e2f755abbe64b259|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_001.html|43132|23ece7fd2910b12c0e6c493eeb88393c74586c685b169086a0290c64abcb14f7|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_002.html|43654|19a8777d11671502edbab8554d1bd28265016128a20993b4153a5ede59888f51|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_003.html|43796|0b1270dc1fb0af46ac88ab373d33c20e0e753e0563bc664e531cfa12b9685fcb|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_004.html|44204|1e8aeccfa3abc6e14282f2f2a2a2628909d3bd9f2b32c58e12194f9bddc71075|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_005.html|43141|e385da9448c7d854548f790181335529c51f579b4b587a504abb34e65a0e8093|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_006.html|43465|3b124815b214b757e1c6258c2f61e653a1deeddf3e3f03671be61b6baf09e967|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_007.html|42908|e160debadaa060eda65251e6b428b73fe1ac1182318175e3ff196ee9b931d88b|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_008.html|43671|49338e963d54ff90191bbfb0e7333b2429c0b7e468a3b012e9b3f2c08dd7765c|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_009.html|43788|e027ac86a23d3bda4ad834adf49624071eb74a2d9e7d5e6c80cd108ec84be38e|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_011.html|43690|11e62c4889bd48036a7bb05f8bdfb152ec9bdfb8523bec35a70a73bba4eaa596|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_012.html|45068|b19f3d0e5317b27f00947d6dbace56f53d0db046ff27e1ea804222482292544a|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_013.html|48157|34c165caca4479917cb73584969c8452ded4f2c11c0cf383f9338e71db858f87|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_014.html|44170|f9c4f05b320565c2efeb20dde8c678c7fd98dc36134eb35bb982c7bedaad6988|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_history_now.html|46128|d51de637f142ad5f11ca8bdf8d127bc73291e018e14f66d57040dc4c774cefc1|Review|
|agent_w4_macro_longitudinal_recession_panel/jp_takarakuji_proceeds_top.html|46798|9185e44c159e2dae58616e719f0f462c8f8f196b461b80ebf217c2f10368c7d4|Review|
|agent_w4_macro_longitudinal_recession_panel/kr_datago_15088747.html|209292|4e48387637ec46bad4c9c2e65fde9e3679a0d2fa64f1b127b18c4da2e7840223|Review|
|agent_w4_macro_longitudinal_recession_panel/lu_loterie_ar_2022.html|164422|d3a11799f72ae9cc76d87750e9b2b60619d7cddc3ccf37490a1968de74636b87|Review|
|agent_w4_macro_longitudinal_recession_panel/lu_loterie_ar_2024.html|180816|7782e15662e3edf067ae23ebba1420f42aeaae4b6bf78bc5790bbac173aa6c20|Review|
|agent_w4_macro_longitudinal_recession_panel/lu_loterie_chiffres_index.html|136364|c69c656412a00f4b72b87c5ea7aa71ea7e14a187cd5da338a3bd656c85bb6767|Review|
|agent_w4_macro_longitudinal_recession_panel/lv_datagov_azartspeles.json|121644|fdf1ad3bf354fa6b1ffad5737cb237e3af59f2204bbb8109c9a5bd301026a27e|Review|
|agent_w4_macro_longitudinal_recession_panel/lv_datagov_izlozes.json|33131|1ca5b539bdc0fe7ee220f1489b482a69fd1b5d173e78d53b63743db46a191eab|Review|
|agent_w4_macro_longitudinal_recession_panel/lv_iaui_azartspeles_2015_2025.xlsx|20373|734eef4f49f58cbfdcab7671e819e759cdaff561fafa8a6065356cd41816f9fa|Review|
|agent_w4_macro_longitudinal_recession_panel/mt_mga_reports.html|129171|914ea3ec1384e5f2dfae4dbfa062a99152ff04253afb1e13a028cd1a5b83b345|Review|
|agent_w4_macro_longitudinal_recession_panel/nl_nederlandse_loterij_2025.pdf|688616|ba7bcd8292688949cc4ab9e9136a1263f49ffabe9554e20ff3d903fc863f4d24|Alias of agent_w2_global_financials_ppp_nl_jaarrekening_2025, w3_nl_jaarrekening_2025|
|agent_w4_macro_longitudinal_recession_panel/no_lottstift_reports.html|69065|d4ac63639cd9577e97b938d98023abfbc0c06ec0f30347a1e2755693f51c6c2b|Review|
|agent_w4_macro_longitudinal_recession_panel/nz_dia_expenditure_live.html|15611|55391548f70f30593a0802d631853cbf75b6975edec34d03aed5a8856bf0d857|Review|
|agent_w4_macro_longitudinal_recession_panel/nz_lotto_reports_index.html|29078|c08aaf2e4bff8a9e6ad9678fe1ae0029e69a23fb25d82dbfb7dfa572b9e04716|Alias of w3_4_lotto_nz, agent_w3_state_fiscal_capture_nz_lotto_reports_page|
|agent_w4_macro_longitudinal_recession_panel/pl_danegov_gambling.json|47767|06371845b83d5e5dac4addd70cdb15ea451652b3e36f252ff42d5534b8da46d6|Review|
|agent_w4_macro_longitudinal_recession_panel/pl_mf_dataset_1379_resources.json|26021|3faf89ebb537e24ce58398ed6f61bbb6182e718f53a4f7fbdfde1787888ca9d2|Review|
|agent_w4_macro_longitudinal_recession_panel/se_spelinspektionen_omsattning_kvartal.xlsx|15801|f5aeaf3a9796b7c8b69aacd6847b8d6639539a8243f98fdd16cf0709358ed98f|Review|
|agent_w4_macro_longitudinal_recession_panel/se_spelinspektionen_spelmarknaden_2025.pdf|402010|ced23b0bda737f660a50fe6979d7a613bc3d31221a051e75149de7438acad697|Review|
|agent_w4_macro_longitudinal_recession_panel/se_spelinspektionen_stats.html|111215|77e53f1b4478cc0d1ed0911a3b2a34f7905544c1c6562d4be83ed4b985bb1750|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_cbc_annual_fx.html|67210|0b0c833f20269e168e9d72eeda199946e1f025245f53339628c6e35640c8b637|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_cbc_fx_645.html|44976|937ebce65aa30a5283fc1cdb4c65a337b1316257f24fc414c89d55096fc3af4f|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_cbc_fx_page.html|67210|0b0c833f20269e168e9d72eeda199946e1f025245f53339628c6e35640c8b637|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_datagov_72921.json|2675|b6ae429cfb3e6c518c30ae8928f57541f64a2cc171aa561d04ba399d29506069|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_mof_d3_other01.html|70307|0fa5be17e2f6090a0b1eeb27005b6fc91954813f47b11ba0fe09714aff9ec51b|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_nta_1521.html|65869|4c6719f338053211302ca39141d7479532a975a22a6c060a2a8eb9d36c99236a|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_nta_1522.html|91211|a7b8097ec50810af88e8b6106a91e88548d9f65c293c7a3c545039b548208152|Review|
|agent_w4_macro_longitudinal_recession_panel/tw_nta_1525.html|65384|be82286d2a8fba0fc7e514a1794379b43c532cdbcca46060cde2d291bd57d323|Review|
|agent_w4_macro_longitudinal_recession_panel/uk_gov_nldf_search.html|113577|dc2693ac635d7cbf215397e9efc58562b15034cb0e90fc064670f9d8fc1f8a43|Review|
|agent_w4_macro_longitudinal_recession_panel/uk_govuk_nl_search.json|26119|b35b61fb9550f59c77e3eb1702a7cfcfc63db324cc5d1756bb7eaee864752d18|Review|
|agent_w4_macro_longitudinal_recession_panel/us_census_00statess.xls|143360|30b8261ec3365f1bbd79284e73b14b644175e07755c0f71431b0d9c52e74c7b8|Review|
|agent_w4_macro_longitudinal_recession_panel/us_census_01statess.xls|140800|39fbaba8f5549f59249339c6b645d22469c2b06e76275c37aa369e9c911e723c|Review|
|agent_w4_macro_longitudinal_recession_panel/us_census_02statess.xls|104960|9b05ec5fc88510877320deb4913d5553e7f148842af0feef79fd4d64602d7c4b|Review|
|agent_w4_macro_longitudinal_recession_panel/us_census_99statess.xls|147968|2d37f3462a6041216eb4047e2a0efce0307508d9ee206235f9418fea25dc0689|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_de_dltb.html|34431|503c0d1add44a332710bf4bc92d74af39faed4f6ff4df5df8918c0a2c8ac8658|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_en_uk_national_lottery.html|286737|263078aab75443fa5cb0687ab2a5354904903248f700a31888823d7049385cf5|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_es_selae.html|85155|81521ce8d485501036536959ab5c35da711b4c0b0fee040e43e49861fd9d0cdf|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_fr_fdj.html|1204|ac67ed8fb2d30b1ae386f83b41662c42e5ca894e798e84ea5e5d2e73dd78d008|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_fr_fdj_full.html|223192|b6d78cfd5556e2aad43a93373ea86d6f917c150df798f085035cbb6b811cc40c|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_ja_takarakuji.html|237189|05b9676949befe7bd030d35986d8d812bd5b8a3b7d395b8374fecafd8bfa9d13|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_ko_kr_lottery.html|202669|a7ae915224faf53b9369691f315fceb5cc7f49144d4f00b2376b6d0ad2a4cb85|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_zh_cn_sports_lottery.html|25637|a430da28312da64800ba49bde99f3a59a29649e8efa462c319a94532280f242c|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_zh_cn_welfare_lottery.html|27499|50214b0de265b9e8c07b53262b6f0ae4aa13313d5106fdc0f444e050b7917b7d|Review|
|agent_w4_macro_longitudinal_recession_panel/wiki_zh_tw_welfare_lottery.html|160340|9add55efea7129918999cbb6f53018d50b149854a06c9d9fdbddef52576afda7|Review|
|agent_w4_macro_longitudinal_recession_panel/za_nlc_ar_2004.pdf|3206472|740fdb41858ebbd968bb43922c3ee3a9ffa4f33cfad74f3c0ef90c6cd2bd3ef3|Review|
|agent_w4_macro_longitudinal_recession_panel/za_nlc_ar_2017.pdf|14220745|63c21b23213ff33f2b5dda2117979a7bc62e2756f844b6d6ca1c3b9b487cc288|Review|
|agent_w4_macro_longitudinal_recession_panel/za_nlc_ar_2023.pdf|3596566|26e0c25357c22ddcc72d52d004559bcb642dbb867706786359ec6b4162785468|Review|
|agent_w4_macro_longitudinal_recession_panel/za_nlc_ar_2025_26.pdf|10782248|5d003d5068da11ec31442e7232d90bae2ee8f73814575f1be727447a05beb062|Review|
|agent_w4_unclaimed_and_charity_postcodes/_fetch_inventory.json|69163|2758d7a801ddfafa963e8bf6019bb2886e4281658950165e99b85dc8353865ea|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m1.json|13276|dae13d29c0834ab5994136127b39009bc6a1dae19f43b813618e54376b4e695c|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m2.json|3501|7ad17eb6daf5169f64083a74a549c67d43fb40ed99e52f28367e5882c23f61ff|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m3.json|10094|27ad7a763290da672ce8b648f77b747add998c3c3d81f25eaff7ed516af67766|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4.json|3305|a0a507c8601d149da7b3ec0e31284e3b9827c30a66d7331c9ec5efd586b8dd7e|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4b.json|835|0ad646a493a4f99f3280eab56a5719cdc04bff7cf868abf0a9fa4a8a6e33cb8c|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4c.json|2013|fc1c58912f5a0a50b1f593fc1aa93d7e2b25c8f3c267afb4a6d05b1d80b2f3c2|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4d.json|5595|042191af35340ee69e690a3fc899e2ec8f972e26ae5b5dcd2473d495b1d0a0ae|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4e.json|647|e8217e55bb0bc8ed2e7b2e1fc70489059c830d2f5e3beb013ffdd1ff0af1ef6c|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/_meta_m4f.json|652|4c4dd897c7f5fea6d1ef2e828fde46c4b9f8cccb680cb03709512fb80d2bdd1c|Local index candidate|
|agent_w4_winner_counts_and_jackpots_surge/at/NN_W2D_STAT_Lotto_2017.pdf|65646|95798f004e3ffe02ba2fe399963ba584e84968497c7407f6267fdde876a1bd55|Review|
|agent_w4_winner_counts_and_jackpots_surge/be/be_natlot_api_lotto.json.gz|10552|0d4167711a7a55f523ad9aaabfe3c906f2c089382689377d85d00818c25e3587|Review|
|agent_w4_winner_counts_and_jackpots_surge/le/za_powerball_winners_2015_2026.json.gz|803953|886f74e885a65a3a41a5279f4e4796a0545090e7791150dcdd1bd0b73f5606cb|Review|
|agent_w4_winner_counts_and_jackpots_surge/nz/nz_pathway_official_2025_2026.json.gz|21802|7401d3333205939dce49433761064906e3a20639ccd010a1531132a040059e0e|Review|
|agent_w4_world_new_countries_draws/bo_ru_icons/_meta_bo_ru.json|1475|aa774dce31b4bc46aad7f6e372d7173bcd53bf78122997f71e4713502bdecfcc|Local index candidate|
|agent_w4_world_new_countries_draws/lotteryguru/_meta_lotteryguru.json|27262|5c0caf00784457171de36707d0f6a860a30206d6efb0c722c25787a0994bafca|Local index candidate|
|agent_w4_world_new_countries_draws/lotteryguru/mw_mega_jackpot.json.gz|2148|cbae4bcc594f3df79365520a508a5a8bfebebe38f2190deb0704448dab1a0e06|Review|
|agent_w4_world_new_countries_draws/magayo/_meta_magayo.json|30656|59689da8fadf9d58b21a5378b05f5adeda84cfae7850cf3116657d8e3c3b47d7|Local index candidate|
|agent_w4_world_new_countries_draws/official_latam/_meta_official_latam.json|3132|8cd3ff5feec601a4402d34294d888cc2ebbe41c28be11533bc76076825c27d39|Local index candidate|
|agent_w4_world_new_countries_draws/official_world/_meta_official_world.json|6242|c9d69fb70404b6c7ac6e55eb5d7d531afca965a1f777e1acfb48916e1fec8147|Local index candidate|

</details>

## 5. Cross-table economic and substantive exceptions

### C14 · CRITICAL · 151 Eurojackpot zeros contradict the archived top-division feed

The strongest winner-data contradiction emerged from a cross-table join. Of 192 `jackpot_records`, 171 have a matching game/date and 139 have at least one populated winner count. **25** have at least one different count. Use this triage query, then disambiguate by modality and session.

```sql
SELECT j.record_id,j.n_winning_tickets,d.draw_id,d.jackpot_winners,d.source_id
FROM jackpot_records j JOIN draws d USING(game_id,draw_date)
WHERE d.jackpot_winners<>j.n_winning_tickets ORDER BY 1
```

Thirteen Eurojackpot record dates with zero winners demanded a direct file check. In `data/raw/agent_w2_europe_draws_expansion/enrichment/veikkaus_eurojackpot_2012_2026.json.gz`, match sorted results[0].primary and .secondary to the main and bonus sets in `draws WHERE game_id='eu_eurojackpot'`. All **1,017** canonical keys are unique and all 1,017 archived results match. The source UTC calendar date equals the DB date 859 times and is one day earlier 158 times. Extract prizeTiers[id=1].shareCount. The feed has **172 positive, 845 zero**. DuckDB has **21 positive, 995 zero, one missing**. In the 1,016 comparable records **153 differ** (151 false zeros relative to this feed, two different positive counts). On 2015-05-15 both Veikkaus and hf_eurojackpot_results.csv give one versus DB zero. 2012-08-10 is null in DB. On 2020-02-21 the HF mirror and Veikkaus disagree. Resolve feed scope before replacing values.

`pipeline/collectors/agent_europe_draws/02_parse_and_stage.py:632–673` attaches Hungarian counts to a source ID whose file contains only date and balls. `pipeline/collectors/agent_w2_europe_draws_expansion/02_parse_and_stage.py:913–923,967–1004` keys by UTC date and preserves existing non-null counts even when enrichment differs. Confirm national versus pan-European counts with the operator, retain both scope and unit, cross-check identifier, date and outcomes, document conflicts and regenerate European FE results. As a control, I parsed FDJ's three archived EuroMillions ZIPs and matched all 1,068 European Tier-1 counts by date. This includes a zero on 2024-10-11, in conflict with the record dated that day. Verify the record's date and source.

The other conflicts include China (one individual versus 60/117/136 winning bets), ca_lotto_649_2023-09-27 (Gold Ball yes, main draw zero), cz_sportka_2013-11-03 (two sessions), nz_lotto_powerball_2020-08-15 (rolldown), be_lotto_2013-12-28, es_bonoloto_2023-12-11, es_el_gordo_primitiva_2011-08-07, es_la_primitiva_2015-10-15 and mx_revanchita_2024-06-05. Split definitions before treating them as numerical errors.

### C15 · CRITICAL · Published payout correlation depends on imputed or partial coverage

`v_country_economics` uses the latest eligible observation by operator, preferring prior-year prize data within one year. It reports MAX(year) for possibly mixed vintages. `pipeline/transform/build_database.py:1108–1127` falls back to AVG(payout_ratio_pct) when no paired prize turnover exists. The four low-coverage cases are TH 0% coverage/60% RTP, PH 0/55, VN 0/55 and CL 57.3/41.4595. These enter the 21-economy “pure” comparison and the state charity comparator despite different data quality. Repeating M09 on `WHERE NOT includes_blended_casino_sports AND prizes_coverage_pct=100 AND weighted_rtp_pct IS NOT NULL AND gini_index IS NOT NULL` yields n=17, **Pearson −.463 (p=.06134), Spearman −.184 (.48003)**. The top-rate scenario still gives −.620 (.00796), −.598 (.01122). Publish actual and assumed RTP separately, report coverage on each row, and confine the main realized-return analysis to matched turnover and payouts. Explicitly test the effect of incomplete and mixed-year coverage.

### M16 · MAJOR · Product, ticket and pricing units

- `SELECT game_id,odds_denominator,g.jackpot_odds_denominator FROM prize_tiers JOIN games g USING(game_id) WHERE tier_rank=1 AND abs(odds_denominator-g.jackpot_odds_denominator)>1` finds seven differences. In addition to ZA, ca_lotto_649 5,000,000 vs 13,983,816 (raffle vs matrix), cz_sportka 69,919,080 vs 13,983,816 (Šance), in_kerala_state_lottery 9M vs 10.8M, lt_keno 408,073.5 vs 503,880, mt_lotto 511,038 vs 43,949,268 (Quaterno). Latest history by (effective_year,effective_date) gives nz_lotto_powerball 38,383,800 vs 53,737,320 and pt_totoloto 24,795,926 vs 24,789,492. Specify ticket, event, version and stake. Review fractional odds as probability reciprocals, not necessarily integer ticket counts.
- `jackpot_records` maximum es_el_gordo_navidad_2025-12-22 is **$3.132B across all tiers**, 198 series. Its notes identify €792M in first prizes out of €2.772B. us_powerball_2022-11-07 is a $2.040B single-ticket advertised annuity versus $2.0401B in draws, with $997.6M cash and $628.488M modeled net. ni_loteria_nacional_2024-12-23 lacks net. Rank comparable measures independently. Do not mix national prize pools and individual windfalls.
- `wave3_affordability_extremes.csv` latest 99 observations do give 179.02/.57=314.07, but price_cr_loteria_nacional_2025 buys a full ten-fraction entero. The cited fraction is about 18 minutes. Check stake and income proxies before interpreting the ratio as access. Historical maximum price_es_el_gordo_navidad_1967 is 1,952.64 minutes. Seven historical wage measures are missing. Record nominal unit, inflation series, conversion year and wage basis.

### M17 · MAJOR · Financial comparability and overlapping flows

`operator_financials WHERE accounting_basis='GROSS_SALES' AND prizes_paid_usd+good_causes_usd>gross_sales_usd` returns it_sisal 2023 (107.31%, note flags a record payout) and us_missouri_lottery 2019 (101.40%). Reconcile accruals, carry-ins and transfers. In Colombia the 8,628 entries of `data/raw/agent_w3_state_fiscal_capture/co_coljuegos_loterias_transfers_2024.json` confirm the extraction count. co_national_2024 uses $220.861M sales and $63.325M capture (28.6718%), while co_dept_lotteries_2024 uses $220.675M and 28.33%. The same label needs FX and transfer-definition reconciliation. Besides M13's Boyacá, Medellín and Bogotá appear under other operator IDs. Together the three local rows add $105.376M sales and $22.993M modeled profit to the departmental total. Check boundaries across operator IDs before summing.

The following row-level screen supplements sections 1–4. Extrema are review targets, not findings of falsity. Reproduce in `data/db/lottery_atlas.duckdb` with `SELECT count(field),arg_min(pk,field),min(field),arg_max(pk,field),max(field) FROM table_name`, using P01 keys. Some ties are represented by one ID. Resolve unit differences, retain nulls for unavailable values and include scope flags in default ranking filters.

|Canonical table|Evidence to inspect|Required treatment|
|---|---|---|
|countries|GM 50% top rate, 181 populated rates among 223 non-INTL, CN first year −200 vs timeline −205|Obtain dated statutory text instead of generic membership/homepage links, label imprecise dates and distinguish unavailable from exempt.|
|operators|it_adm_public_gaming $170.312B, us_oregon_lottery 20.89% vs pl_totalizator_sportowy 91.48% payout|Separate all-gaming aggregates and product mix.|
|operator_financials|1,135/1,146 USD sales, 728 paid-prize amounts, 789 good-causes amounts|Require explicit accounting basis, coverage and carry-in reconciliation.|
|games|425 nominal RTPs, ro_joker 40 through es_el_gordo_navidad 70|Use game rules in force. Distinguish nominal and realized returns.|
|game_rule_regimes|759 main-pool sizes, mx_gana_gato_r01 5 through br_lotomania_r01 100|Support grid, zero-based and raffle mechanics separately.|
|historical_timeline|bce205_cn_han_dynasty_keno_slips to prospective 2028 phaseout|Add date precision and event status.|
|draws|vn_vietlott_power_655_2018-03-08_1 350,981,591,250 local, winner extremes C03|Enforce currency and prize-type filters.|
|sources_manifest|commons_imageinfo_batch_21.json is a two-byte empty object. w4_4_gr_opap_ar_2017 194,406,789 bytes|Validate payload and content relevance before crediting evidence.|
|prize_tiers|us_millionaire_for_life_t01 $18M, pe_la_tinka_t01 84.1673%, three NL odds missing|Separate annuity present values, pool shares and conditional sub-pools.|
|jackpot_records|C14 and M16|Require scope-qualified references.|
|civic_projects_funded|Only 34/193 USD amounts. us_ny_aid_to_education_1967 $86B cumulative vs $460k Rochefort|Separate ongoing programs, buildings and lottery share of cost.|
|cultural_traditions_catalog|br_jogo_do_bicho_animal_folklore 446-character description, 28/190 URL-token matches|Check source-language paraphrase, historical applicability and rights.|
|archival_media_manifest|media_w4_it_colosseum_fondi_lotto_law662 12,051 pixels wide, 1558–2026 creation years|Separate object and photograph dates. See M14.|
|macro_indicators_ppp|IN 23.0 vs NA 59.1 Gini, SS $1,154.89 vs SG $163,353.99 PPP/capita|Keep survey year and income/consumption concept.|
|state_fiscal_capture|bj_national_2024 1.063% tax floor, us_south_dakota_2024 73.9499% mixed VLT, us_west_virginia_2024 7.3232% of taxes|Split floors, GGR and gross bases, flag 12 missing capture percentages.|
|game_profitability_economics|gr_opap_vlts_2024 2.41% margin, us_ny_win4_2025 50.48% despite absent RTP, us_ny_lotto_2025 56.98% post-tax take|Distinguish observed transfer from model. Only 177 USD sales.|
|draw_hardware_and_rng|Four ball weights (3–25g), six set-rotation counts, 45 migration years|Do not infer physical causes from sparsely populated equipment data.|
|participation_and_demographics|part_hk 0.97 vs part_th 326.28 outlets/100k adults, participation 21–70%|Align retailer and survey definitions.|
|ticket_price_history|329 wage values, 331 real prices|See M16.|
|famous_cases_dossier|46 impacts. w4_case_1956_gb_premium_bonds_prize_linked_savings $150B holdings, w4_case_2024_gb_camelot_to_allwyn_fourth_licence $48B projection|Separate stocks, forecasts, turnover, damages and payouts.|
|lottery_regulation_and_governance|reg_at and reg_gi age 16, reg_ar 30 days vs reg_at 1,095 days, 58 missing WLA levels|Verify effective dates, statutory exceptions and avoid calling null “uncertified”.|
|unclaimed_prizes_and_payout_rules|uncl_agg_au_tlc 2,190 days vs jurisdiction table maximum 1,095, uncl_agg_br_caixa 4.906%|Code local/product exceptions. Nine observed percentages cannot represent all markets.|
|macro_shock_longitudinal_panel|cn_1988 +1,800% nominal, cn_1997 −43.8147%, mt_2024 2.46354% of GDP|Publish trim list below and separate low-base growth.|
|charity_and_postcode_lotteries|clot_nl_grote_clubactie 80% vs clot_es_once 8.98%, UK NS&I £24.267B deposits vs £133.155B stock|Separate deposit flows, charitable allocations and actual prize yields.|

### P08 · VERIFIED PASS · Macro growth arithmetic

No duplicate (iso2,fiscal_year). All 529 nominal growth values have a consecutive prior year and agree within .001 pp with 100×(sales_local/lag_sales_local−1). Ten real changes over 60% in magnitude are cn_1988, cn_1990, cn_1992, cn_1995, cn_1998, cn_1999, cn_2005, cz_2012, hk_2022 and kr_2003. Confirm reporting finality for the two 2026 records.

## 6. Report-to-data ledger

### P09 · VERIFIED PASS · Independent full-row and report checks

I strengthened P01 by streaming **every cell of all 24 tables** through three DuckDB cursors with one thread, in 8,192-row batches. CSV used explicit DESCRIBE types, quoted fields and parallel=false. Normalized empty VARCHARs to NULL in all three projections. Exact Python tuple equality, matching end-of-stream and no row-order differences. This avoids reliance on hash collision assumptions. The comparison cannot distinguish a blank from an intentionally empty string. A second in-memory replay of `pipeline/validate.py` also reproduces all 117 lines of `research/DATA_COMPLETENESS_AUDIT.md` including its Top 50 and registry breakdown. The validator's blind spots remain.

`README.md:9–36` has the correct counts for **all 24 canonical tables** in P01. Database size 120,860,672 bytes. In the draw-to-game join US operators comprise 46 local jurisdictions plus two multi-state operators. 223 codes excluding INTL have zero literal unknown tax or monopoly labels and zero none_known. 168 observed Ginis, 200 observed PPP totals. Governance contains 106 national rows plus 45 states and DC, WLA level 4 counts 51 and eight, observed age 16–21 and deadlines 30–1,095. Civic spans include 1441 and a 2018–25 project. `STATISTICAL_AND_COMPARATIVE_FINDINGS.md:9–17` counts of US Powerball/UK/EuroMillions/Israel/Peru regimes (7/2/3/9/6), main nominal 70, BH 13, bonus nominal five, BH one, lag 24/573 and sums 80/728 reproduce for the published code. BO's 17 rows are outside the 119-code test sample. P04 and P06 establish arithmetic reproducibility of the generated tables, including the economic rankings, even where an input definition fails.

### M18 · MAJOR · Corrections to the front matter, schema and completeness claims

|Path and lines|Conflict or qualification|Replacement or control|
|---|---|---|
|`README.md:7–19,36,49–51,67–70`|Zero FKs, readiness, licensing, perfectly segmented “verified” histories, 100% legal evidence and primary-only archive claims exceed tested scope.|Use C01–C07 and C11–C15. There are 224 catalog entries including INTL, 120 draw codes including INTL, 64 financial codes, 63 with sales and 62 selected economies. Timeline ends 2028 including plans.|
|`README.md:22–37,43–50`|26 digital shares vs 27 present. 99 price and 107 prize games are called flagships (88 and 82 flagged). 343 photos start in 1558. The 296 publications are a separate CSV. 192 is the record inventory, 191 haircut inputs. Four numbered studies combine multiple outcomes. Priority and peer review are not demonstrated.|Use explicit eligibility, S3 samples, M11/M14/M16 and the dated corpus below. Replace “zero scraper artifacts” and “all dual-source” with per-case evidence.|
|`docs/DATA_SCHEMA.md:3–226`|The eight enumerated source headers match staging. Curated adds four columns (M01). Table 9 has no field dictionary. Statistical IDs sometimes differ from real regimes. Local outputs contradict an entirely remote URL contract.|Generate separate ingestion and curated contracts and document units, nulls, derivations, decimals, CSV encodings, INTL/JG and conditional keys.|
|`docs/DATA_SCHEMA.md:232–286`|Table numbering to 25 includes one derived table. Table 16 claims 52 national, 17 claims 28 countries/43 operators, 18 lists 152/66, 19 lists 67, 20 lists 61/50, 23 says 17 countries for 35 notable tickets.|Update to 82, 42/68, 262/78, 78, 99/78 and **14** codes respectively. Distinguish 14 charity codes including INTL from 14 sovereign countries. Replace full-attribution and expiry-floor claims.|
|`research/DATA_COMPLETENESS_AUDIT.md:34–65`|The checks printed are a subset. Its 25 countries with prizes and weighted RTP is the joint count. 29 have RTP and four lack full observed coverage. The denominator 223 excludes INTL. A registry hash count is not file completeness.|Add unregistered files, source-content tests, exemptions, partial coverage and failed constraints.|
|`research/NOVEL_EMPIRICAL_STUDIES.md:9,67–70,128–173`|“Complete”, “flagship”, 455, all N≥35, and income invariance fail. The Netherlands even promotes rank 4 to the displayed top because ranks 1–3 lack odds.|Use C08, M07, C09, M08, M09 and C15. Replace claims in `pipeline/analysis/run_novel_studies.py` itself.|
|`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:3,9,48,88–92,107–111`|20 canonical tables is stale. National and state sums overlap. The seven named GGR percentages round correctly but omit MT, SE, SK and CY. The 8,628 Colombia rows and 23/45 education counts hold. C19 covers the fiscal source replay. Country-specific earmark, withholding and statutory narratives require report-page evidence.|Use 24. Label amounts as different years, separate tax bases. 102 named nonportfolio games versus 103 across all lines. See M13/M17.|
|`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:109–121` and `README.md:45`|Narrative says $76.44B/$27.90B draw sales/profit vs $74.40B/$13.89B instant and $102.76B/$13.14B sports. Daily margin 40.20%.|The generated hierarchy gives **$83.28B/$30.12B**, **$88.41B/$16.00B**, **$104.96B/$13.27B**, median **39.68%**. Ratios about 1.88 and 2.27. Georgia 52.49/66.21/79.13 and 11.87 margin and NY five at 50.48 reproduce. Recalculate after deduplication.|
|`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:232–249,351–352`|China post-period .927, stale secondary-source status, 88 “verified” DOIs, 15/15 natural experiments and 1593 image start.|Use M19–M21 below. 88 rows contain DOI-shaped references. Economic natural experiments number **26**, 24 with DOI-shaped references. Presence alone cannot verify relevance.|
|`research/WAVE4_GRAND_FINALE_SYNTHESIS.md:3–18,69–113,136–183,200–202`|See M10, C10, M11, M12. Legal rows include six unknown ages and one blank anonymity rule. 72 game summaries include 26 nonflagships. Publicly available outcomes do not verify device internals.|Show model samples separately, give unknowns a separate category, label comparator definitions, remove “all nine independently dual-source” and physical-cause certainty.|
|`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md:4–18,90–117`|Legacy counts hold for the staged subset. 361 events/77 codes/nine categories (22–79 each), 81 country rows, 11 files/1,345,296 bytes, 91 works/91 DOIs 1960–2025 with 11,454 citations, median 53, OA 27/91. Only 198 exact dates present. 41 timeline URLs mention doi.org.|Label the phase and scope. Check year consistency only on dated entries. Avoid implying every event has a DOI or exact date. The five diffusion waves, four archetypes and typology are interpretations.|
|`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md:5–47,92,105,119,133,147,160,173`|34 files/3,636,321 bytes. 91 + 205 = 296, including 294 distinct normalized DOIs and two arXiv-only records. 108 from 2020 onward, 99 new and 28 from 2026. Earliest **1954** (sprowls_1954_historical_analysis_lottery), 38 preprints, 249 journal articles. **207 abstract snippets** need rights review.|Correct README's 1960 and peer-reviewed claim. Label historical 283 tests, 338 regimes, 114,855 winner rows, 166 first years and 612,146 draws as a prior snapshot. Current 751, 796, 306,217, 183 and 3,008,348. Search hit counts, world priority and absence of prior work are not independently established by the catalog.|

### M19 · MAJOR · Comparative findings, China, Spain and Italy

`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:3,9–17,39,58–102,250–268`. Fix literals in `pipeline/analysis/generate_findings_report.py`, especially lines 230–259. Bonus heading “0 FDR” contradicts one. The four named borderline q-values are .0175692 for Arizona and .0222327 for all three others, not .013–.017. Spiel 77 is closer to the threshold at .0361551. Rank no_extra only after M07. Scope “exact” to the variance factor. Do not equate any p>.05 to complete uniformity.

- China. The front drum n=962 χ²=283.510 p=3.9098×10⁻⁴¹ through 2013-08-31, and n=2,002 χ²=35.141 p=.41387 afterwards. Back-drum p=.30893 and 1,593 SSQ p=.25592 reproduce. Full-series p=2.6445×10⁻⁸, q=3.9721×10⁻⁶ is fifth by p. This is not a lone extreme. The fifth block counts 199, 182, 173, 200, 216, 171 and 201 sum to 1,342 vs 962. Under the fixed-window null, (1342−962)/√(962×5×.2×.8×30/34)=**14.5824**, not 14.13. Numerically convolving the Hypergeom(35,7,5) mass 962 times gives one-sided tail ≥1,342 of **3.8067×10⁻⁴⁵** before searching windows. The per-ball increase vs the average of balls 1–28 ranges approximately 38–74%, not 40–51%. Only **404/962** have stored extraction order (position shares 28.47, 30.45, 29.46, 26.49, 28.47%). A boundary of Aug 28 differs from the Aug 31 grouping. There is no 500.com URL in sources_manifest to replay the 962/962 comparison. Mark the independent match, attribution of priority and exact hardware change unverified pending archived evidence.
- El Gordo. The 215 outcomes, 32 endings in 5 (+2.387), eight endings in 1 (−3.069), p=.013285 and q=.292025 match. Only 15640 (1956/1978) and 20297 (1903/2006) repeat. El Niño 119 p=.287405 and Brazilian Federal 6,109 p=.924921 match. A birthday-problem expectation needs dated, overlapping supports. The 215 El Gordo draws trace to agent_europe_draws_es_el_gordo_wiki, the single BY-SA-labeled draw source. Document the independent factual extraction basis.
- Italy. 77,704 is the ≥1939 subset while the eleven wheel rows actually sum to **105,915 from 1871**, p range .0373–.9201. BA and VE are nominally below .05. No wheel survives BH across eleven. Milan Jan 1995–Jan 1999 yields 312 draws, χ²=75.751, p=.84049. A marginal test is insufficient to identify or rule out manipulation.

### M20 · MAJOR · Wave 3 forensic windows and attribution

I reconstructed frequency vectors from `draws` by game, inclusive window and component, using ordered digits for barrels and JSON extra_label for sessions and machine numbers. For blocks of size b, use variance n k (b/N)(1−b/N)(N−k)/(N−1). Values below use the historical null before any window-selection adjustment. Files for this subsection are in `data/raw/agent_w3_hardware_rng_and_forensics/` and `research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`.

- Lines 21,35–67. Lithuania matches all 1,252 dates, six mains and bonus against `loterijos_net_jega_2005_2010_full.json` in 2006–09. No overlaps in 8,808 draws. Peak χ² main/bonus/combined 241.064, 207.409, 102.220 with p=2.7292×10⁻³⁵, 7.4368×10⁻²⁹ and 4.305×10⁻¹⁰. Main/bonus frequency r=−.83983 (ordinary Pearson p=6.54×10⁻⁹, **not** the main χ² p). Full 2006–18 r=−.89095. Mod-4 mean per-ball shares 9.70, 12.46, 16.66, 19.87% reproduce. 2010–18 χ² values are 97.616/146.393/42.156 and 2019 onward 35.240/30.163/32.514. Correct minor transcription differences. Shared-drum frequency vectors are dependent even under the null. Calibrate correlation under the joint design.
- Lines 76–107. Latvia's archived log summarizes 20/21 agreements. Canonical 24,956 already excludes the identified duplicate. n=6,549 yields χ²=438.329 p=1.7782×10⁻⁵⁸. The block table still uses 6,550. Current 10/10/10/10/10/12-ball totals are 21,773/20,106/21,157/20,332/21,682/25,930. Hypergeometric z values **+5.86, −9.23, +.28, −7.19, +5.04, +4.88**. R-D/R-V/D-V correlations .6580/.6907/.6776. Retain the sample denominator and distinguish summarized checks from independently replayable slips.
- Lines 116–139. CI n=16,243. Digital **Jan 2023 through 22 Dec 2026** gives 5,412, χ² 342.799/223.274/469.966 and p=1.845×10⁻³¹/1.604×10⁻¹³/3.759×10⁻⁵³ for WIN/MACH/combined. **Apr 2023–Nov 2026 gives 5,057 and combined p=2.195×10⁻⁵⁷**. Full-window r=.57575 vs quoted .549. 5,548 repdigits in 54,120 values (10.251%, finite-population z=11.75, independent-ball z≈11.12). All eight in top 19 reproduce. Classical daytime 9,113 p=.3754 and Ghana 5,457 p=.2666 hold. Digital 2022 n=764 p=.74719 is WIN only, combined p=.37775. The 932 weekend draws give 10.10%. A date filter from Dec 4 gives 73 digital rows. The raw `data/raw/agent_w2_apac_africa_expansion/ci/lonaci_loto_bonheur_all_months.json` actually has 72 digital entries with entryHash, 61/720=8.47%. Keep that filter explicit. The curated label uses entry_hash (84 rows, including all 72 digital cases). See pipeline/collectors/agent_w2_apac_africa_expansion/04_parse_and_stage.py:1664. The feed is a single operator source. No mechanism, intervention or cure is verified.
- Lines 148–169. Australia n=217/783/1,094 for 1986–90, 1991–2005 and 2006 onward yields p=.68957/9.7812×10⁻¹⁰/.20824. Peak 1990–2004 n=783 p=5.0516×10⁻¹¹. The **.4007** correlation belongs to **1991–2005**. The peak window gives .4285, both 15/15 positive pairs. The later pooled result coexists with barrel p=.00657 and .03421. The archived verification log records two full newspaper matches, one 5/6 OCR disagreement and 26/26 in 2010. Describe sample coverage precisely.
- Lines 173–196. The stage-specific 152/66 inventory is reproducible. Joining it to today's draw_statistics gives **275 tests / 149 games / 65 codes**, not the old 290. Freeze the old statistics or use M12. Machine upgrades, rigging exclusions, exact changepoints and causal accounts throughout these sections need independent records or prespecified replication. Similar source feeds need not be independent.

### C16 · CRITICAL · Wave 4 archive denominators and causal conclusions

`research/WAVE4_NEW_ANOMALIES_FORENSICS.md:20–29,39–45,82–87,124–127,148–155` and `README.md:44`. I reparsed the archived outcomes under `data/raw/agent_w4_complete_hardware_participation_prices/`. Exact keys are ISO date + session for Ontario and date for the other three. Compare ordered German digits with leading zeros preserved, sorted keno multisets elsewhere.

|Archive|Available keys|Common keys|Exact outcomes|Fields compared|
|---|---:|---:|---:|---:|
|ca_ontario_daily_keno_lottonumbers_2015_2025.json|8,027|7,966|7,964|159,320|
|de_spiel77_dielottozahlende_2000_2013.json|1,322|1,278|1,278|8,946|
|ca_quebec_banco_verified_years.json|3,653|3,653|3,653|73,060|
|ua_keno_lotorezultaty.csv|9,386|9,386|9,385|187,720|
|Total|22,388|**22,283**|**22,280**|**429,046**|

The headline 18,645 is unsupported by this key definition. Even the report's four overlap counts sum to **22,328**. “>319k” is a loose lower bound. `pipeline/collectors/agent_w4_complete_hardware_participation_prices/verify_canada_and_dissect_ua_de.py:94–115` falls back to any session on the same day. Thus 45 date-only cases enter the 8,011 denominator. For 2020–25 strict comparison gives 4,371/4,372 in place of 4,371/4,376. Resolve the 61 absent keys and two common-key conflicts (2019-05-10 evening, 2020-03-27 evening) separately. The German common dates are 618 Wednesdays and 660 Saturdays. Québec covers ten selected years. Ukraine has a 68 vs 58 conflict for ua_keno_2022-01-28_1. That second source is a mirror. None of the 9,386 canonical rows has extraction order. Cite the exact secondary file, obtain authenticated order evidence before calling it official, retain discrepant versions and report sensitivity.

These sources substantiate many outcomes. They do not establish device location, the independence of two downstream feeds, mixing times, tube weights, software causes, or dates of repair. The forensic reports and their executive summaries promote post-selected explanations to findings. Separate source agreement, distributional tests and mechanisms. Require independently dated rules/equipment logs and replication outside selected windows, or mark the hypotheses exploratory throughout.

### M21 · MAJOR · Independent Wave 4 statistic checks

Same file as C16. I recomputed χ² by inclusive date filters, true weekday and component, Pearson correlations of ball-frequency vectors and intersection means on adjacent dates in chronological order. P-values are unadjusted diagnostics unless identified otherwise.

- **Ontario, lines 49–74.** Canonical pre-period through 2020-Q1 n=4,289 χ²=165.275 **p=7.140×10⁻¹⁰, #33=1,269** vs reported 3.5×10⁻¹⁰/1,247. Peak Q2 2020–end 2024 n=3,462 χ²=421.213 p=5.535×10⁻⁵², #33=813. The README's 7.37×10⁻⁵² belongs to **3,470 secondary rows** (χ²=420.532). The 875 in Wave 3 is calendar 2020–24, not the peak quarter selection. Post n=1,434 χ²=71.562 p=.39279. Midday/evening r=.56412/.80322/.05558. Peak block counts all match. Post block z from 4,086/4,111/4,043/4,158/4,150/4,038/4,094 are **−.22, +.27, −1.07, +1.21, +1.05, −1.17, −.06**, inconsistent with the column shown. Peak vs post r=−.0721 (p=.5533). Same-day overlap 5.750 vs 5.759. Mean sum 710.391 and z=.299 hold. 2020 vs 2021 r=.70447 (p=1.011×10⁻¹¹), not .644. All ten pairs are positive but the weakest p=.0488 before adjustment. 2021 vs 2023 r=.60567 (p=2.775×10⁻⁸). Annual #33 counts 175/154/179/142/225/214/211 hold. 2024–26 annual p=5.51×10⁻⁷/.667/.720. Pick 3/4 controls n=3,646 each p=.82848/.59667.
- **Germany, lines 83–116.** Full series 3,553 Spiel and 2,683 Super 6. 1999–2006 n=735 p=1.227×10⁻⁹ and .40188. Wednesday 2000-12-06 to 2012-12-26 n=627 gives first p=.96171 and 2–7 pooled χ²=168.468 p=1.2866×10⁻³¹, counts for 2/9 are 228/213. Per-tube χ² 3.064/52.729/25.903/36.812/21.820/39.555/48.518, mean r=.71058 for tubes 2–7. The Saturday 525-row control through 2010 gives χ²=6.069 p=.73295 and 344/378, instead of mixing three periods in one row. Wednesday Super 6 n=525 p=.47407 holds for the shorter span only. Saturdays 1975–98 n=1,249 χ²=11.136 p=.26651 and 859/912. All days n=1,252 p=.28617. Neither matches 1,246/.4837 or the p>.40 narrative. Post-2013 Wednesday tubes 2–7 n=470 p=.66736 but counts **264/253**, not 289/282. 2015–22 all-day p=.52228 holds.
- **Québec, lines 132–140.** Using 2016-02-22 as the coded cut, samples 1,065/7,305/782/3,953 yield p=.40456/2.003×10⁻¹¹/.65444/.37712. Lag means **5.654, 5.761, 5.638, 5.713** vs 5.654/5.719/5.661/5.689. Split halves r=.57316 (p=2.1544×10⁻⁷). The apparent reduction starts before the stated switch. Do not assign the change to that switch.
- **Ukraine, lines 149–172.** Canonical pooled p=3.5143×10⁻⁸ vs secondary 3.5741×10⁻⁸. Positions 1–3 give p=1.5997×10⁻²⁴/.58053/.47321. Positions 2–20 pooled p=.0001081. Position 16 p=.018675 falls outside the printed .166–.983 range. All eight first-position block counts and four set tests reproduce. Machine tallies omit five Latin A rows in addition to Cyrillic А 4,798 and Б 4,583. Reconcile aliases against original identifiers. The five period p-values .11594/.007477/9.648×10⁻⁷/5.369×10⁻⁶/.000515 correspond to all 80 first-position frequencies, not a directional 51–60-only test. Report the statistic and family explicitly.
- **Hardware, lines 176–198.** Live join 417 vs 416, gravity 53 games/104 tests vs 52/103, 9/104=8.65%, median/mean reduced χ² .9946/1.0759 and median p=.4811. Digital five nominal signals in 47 cannot mean zero nominal in the other 46. Zero remaining BH rejections is accurate. 78 of 120 draw codes have hardware entries, 74 match tested games. Missing codes represent 95 games and 13,534 draws. M12 gives the other comparisons.

### M22 · MAJOR · Pipeline controls and latent modeling exceptions

The static sweep read 179 Python files (121,505 lines), including 168 collector scripts under 31 agent directories, and parsed all ASTs successfully. All **119 staged files** have the expected ordered source headers. Staged manifests contain the same 1,812 unique source IDs and paths and no changed URL, hash or tier on the ID join. Staging includes 797 regimes, with ba_loto_5_r01 intentionally removed, and 478 unique event IDs. `pipeline/transform/build_database.py:627–649` drops nine same-day/game/category candidates based on description length. It keeps two probable duplicate pairs without a game ID (1906-09-15 RO and 1993-11-25 ID). Preserve superseded IDs, verify identity and retain citations. `:185–206,288–315,425–433,677–750` can silently fill missing columns, coerce malformed fields to null, infer accounts from free text and discard draws. 566 gross rows lack an explicit [BASIS:...] marker. `:480–499` uses registry currency rates for missing USD values irrespective of year. TW 2023–25 amounts all reproduce at the 2026 TWD rate 33.043897. Label the conversion basis. Add rejected-row reasons, input/output reconciliation and deterministic precedence.

Replaying all collectors would modify protected directories. I used static screens and selected in-memory source replays instead. 18 Python files reference /opt/homebrew, /Users/ or /tmp/. 22 contain a direct broad except/pass construct. Review portability and logged failures, particularly `pipeline/collectors/agent_w4_macro_longitudinal_recession_panel/build_macro_shock_panel.py:243` and the study fits. The Wave 2 European enrichment at `02_parse_and_stage.py:895–911` consumes a prior curated export keyed by game/date alone. Document the required wave and input digest and handle multiple sessions. Pin mutable inputs (104 manifest URLs contain /main/). Four Australian repo inputs under agent_apac_draws mention GPL-3.0 and 22 registry entries mention MIT. Verify the terms for the actual copied artifact. Public GitHub access alone does not establish a grant.

As a diagnostic I computed C(N,k) times C(B,m) only for apparent independent bonus components across 561 matrix, matrix-plus-bonus and annuity regimes. **19 exceptions** require a typed prize-event formula. The criterion intentionally overflags separate side bets and special designs. Examples include ar_loto_plus_r02, br_dia_de_sorte_r01, br_timemania_r01, do_leidsa_loto_mas r01/r02, es_bonoloto_r02, es_el_gordo_primitiva_r01, es_la_primitiva r02/r03, it_superenalotto_r02, fi_kaikki_tai_ei_mitaan_r02, ro_loto_5_40_r01 (first five of six), and seven all-or-nothing or paired outcomes (ca_ontario_hit_or_miss, ca_quebec_tout_ou_rien, hr_sve_ili_nista, pl_kaskada, tw_win_win, us_tx_all_or_nothing, us_wi_all_or_nothing). Do not overwrite all 19 with a generic formula. `_compute_exact_odds` at :318–342 accepts existing positive values without verification. Test each event separately.

`pipeline/analysis/run_statistics.py:160–175` writes 100×occurrences/draw as rel_freq_pct even with replacement. All five mx_gana_gato entries exceed 100 (maximum 160.651 for 3). Report slot frequency 100×count/(nk), incidence 100×draws containing the value/n and occurrences per draw as distinct statistics. In the El Gordo discussion include the recorded 60,000-ticket regime through 1969. No ticket exceeds the recorded support. Verify that historical assumption from original rule sources.

### N01 · MINOR · Publication polish

Replace literal `nan`, `<NA>` and serialization artifacts in generated tables with a documented missing marker, preserve true zeroes and distinguish probability rounding from zero. Examples appear in `research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md:250–268` and `data/curated/jackpot_fatigue_panel.csv`. Standardize study numbers between script docstrings, figure labels and citations. Give snapshot identifiers and sample definitions in each caption. Use jurisdiction codes consistently and retain textual NA in example readers.

## 7. Additional adversarial checks

### C17 · CRITICAL · Discontinued South African product imports 204 base-game results

The `<title>` and H1 in `data/raw/agent_w2_apac_africa_expansion/za/lottery_co_za_daily_lotto_plus_2026.html:6,189` identify **Daily Lotto**. The requested URL and the output game ID refer to **Daily Lotto Plus**. [Standard Bank’s transition notice](https://www.standardbank.co.za/southafrica/personal/products-and-services/ways-to-bank/help-centre/play-lotto) and the [game archive’s description of the June changes](https://www.lottery.co.za/2026-south-africa-lottery-changes) explain the change of products. See also the new names Lotto 5 Max and PowerBall XTRA for the two affected add-ons in C04. Check the different cascade rules before comparing zero-winner rates.

`pipeline/collectors/agent_w2_apac_africa_expansion/04_parse_and_stage.py:1439–1497` skips dates already present in the Plus CSV and accepts any matching table layout. **204/204** later draw numbers and sets equal the base game, compared with **0/252** matching sets earlier. The Plus series includes 2634–2837 from 1 June to 21 December 2026. Segregate these 204 from the 456-row history, verify the last actual Plus draw and set end dates in the catalog and regime. Check title, final URL, product, session and effective status before accepting any page. Recompute affected outputs. This error survives successful SHA-256, referential and ball-range checks.

```sql
SELECT a.draw_date >= '2026-06-01' AS after_change, count(*) AS paired,
       countif(a.main_numbers=b.main_numbers) AS equal_sets,
       countif(a.draw_number=b.draw_number AND a.main_numbers=b.main_numbers) AS equal_both
FROM draws a JOIN draws b USING(draw_date)
WHERE a.game_id='za_daily_lotto' AND b.game_id='za_daily_lotto_plus'
GROUP BY 1
```

### M23 · MAJOR · Nearby dates and partial overlaps escape game-level deduplication

The following full scan gives **106 flags across 27 games**, including 12 with different adjacent source IDs. This is a review queue. It counts consecutive sightings of a stored outcome separated by one or two calendar days. It can miss nonadjacent pairs or legitimate differences in representation. Do not automatically delete rows.

```sql
WITH t AS (
 SELECT game_id, draw_id, draw_date, source_id, lag(draw_date) OVER w prior_day,
        lag(source_id) OVER w prior_source
 FROM draws JOIN games USING(game_id)
 WHERE mechanic_family <> 'digits_draw' AND len(try_cast(main_numbers AS INT[])) >= 5
 WINDOW w AS (PARTITION BY game_id,main_numbers,bonus_numbers ORDER BY draw_date,draw_id)
)
SELECT game_id,count(*),countif(source_id<>prior_source),min(prior_day),max(draw_date)
FROM t WHERE draw_date::DATE-prior_day::DATE BETWEEN 1 AND 2
GROUP BY game_id ORDER BY 2 DESC
```

- The 12 cross-source cases include **za_lotto_plus_2, draw 2641** with the same six numbers and bonus 11 on 2026-04-29 and 2026-04-30. Compare `data/raw/agent_w4_winner_counts_and_jackpots_surge/cg/za_lotto_plus_2_cg.json.gz` and `data/raw/agent_w2_apac_africa_expansion/za/lottery_co_za_lotto_plus_2_2026.html`. The Philippines contributes the other 11 pairs, five ph_ultra_lotto_658, two each ph_grand_lotto_655, ph_super_lotto_649 and ph_lotto_642. Compare, for example, the 2023-05-06 and 2023-05-07 Ultra and Super results across agent_apac_draws_ph_pcso_lottolens and agent_w2_apac_africa_expansion_ll_ph_658 / _649. Check official local dates and duplicated cross-source imports.
- The 20/80 evening draws on 2016-01-07/08 and 13/14 repeat in `data/raw/agent_w4_all_50_us_states_complete/us_lc/in_quick_draw_evening.json`. Check also 2022-04-04/05 us_wa_daily_keno and 2009-11-20/21 us_mi_keno (22/80). For independent 20/80 events, a specified pair matches with probability 1/C(80,20). Maryland has 26 flags in 9,085 5/39 draws, including 2003-02-28/03-01 in `data/raw/agent_w3_global_draws_deepening_a/us_lc/md_bonus_match_5.json`. Under one independent draw per date, the expected number for offsets 1 and 2 combined is at most 2×9,085/C(39,5) ≈ .032. Check postponements, cancellations and page carry-forward against dated official results.
- Extending M06, self-join draws a and b on identical date and main_numbers across game IDs. Pair counts include Iowa/Illinois Pick 3 and 4 (5,749 and 3,834), Iowa/Indiana (1,929 and 1,919), cy_extra_5 / gr_extra_5 (339) and ba_loto_7_39 / rs_loto_7_39 (286). Some small-space matches are expected by chance. For ci_loto_bonheur_5_90 vs gh_* and ng_* the 1,544 pair matches span 1,408 distinct CI rows, none labeled Digital. Avoid treating the source markets as independent controls for the same events. Preserve the market catalog, map to shared draws and report overlap-adjusted sensitivity.

### Sensitivity within C04, C05, C07 and C17

Using P04’s statistic separately on either side of the documented transitions, the old/new main p-values are as follows. Keep independent control over the version dates. The table leaves other defects in place, including the disputed 2641 pair.

|Prior single regime|Old n|Old p|New n|New p|
|---|---:|---:|---:|---:|
|ie_lotto_r05|1,148|.397764|47|.727417|
|us_az_the_pick_r05|2,225|.404305|82|.580148|
|za_lotto_r03|72|.074591|58|.782198|
|za_lotto_plus_1_r03|72|.374323|58|.531486|
|za_lotto_plus_2_r02|73|.413229|58|.061264|
|za_powerball_r02|829|.263841|58|.364563|
|za_powerball_plus_r02|829|.651437|58|.774612|
|za_daily_lotto_plus_r01|252|.421521|excluded|—|

PowerBall and its add-on retain 5/50 mains. Their 20→16 bonus splits give .57304/.12311 and .81549/.03950 respectively, with expected new cell counts only 3.625. Replacing just these eight original main results with the 15 rows of estimates above gives 69 nominal and the same 13 BH rejections among 758 tests. Replacing the two bonus tests with four and suspending Argentina gives **five nominal, zero BH** among 117 tests (minimum q=.90023). This is a conditional sensitivity run. Final counts require a full rerun after remediation.

### C18 · CRITICAL · Published terms conflict with the proposed release for three large dependencies

This finding concerns specific grants and restrictions, in addition to C13’s general rights audit. I checked the linked publisher texts on 2026-12-22. The conclusions below are conservative packaging decisions. Applicability, enforceability, exceptions and any separately negotiated rights need review. The repository does not show consent covering the proposed reuse.

1. **LotteryCorner.** Its [terms, lottery results and content provisions](https://www.lotterycorner.com/terms-and-conditions) expressly condition republication of its results on written consent. All 214 source records (96,619,227 bytes) are labeled public_facts_only. They account for **1,432,073 draws (47.603%)**, 142 games and 184 recorded regimes, including all 3,941 rows behind the us_az_fantasy_5_r01 main BH rejection. No populated jackpot_winners values in that subset. Withholding just these rows leaves **1,576,275 draws and 432 games** because 141 games lose every row. That remainder is a scope estimate, not a cleared release. Block republication through any file format, scripts containing copied outcomes or derived tables that reconstruct results. Obtain a suitable grant, or reacquire independently from eligible sources and verify event identities before regenerating statistics. Check other large mirrors explicitly, particularly the 226,716 rows attributed to www.lotteryextreme.com.
2. **ExchangeRate-API.** `pipeline/collectors/agent_global_registry/build_staged.py:321–323,644–657,1015–1021` assigns CC BY 4.0 to agent_global_registry_open_er_api_usd_latest. Both the [open endpoint documentation](https://www.exchangerate-api.com/docs/free) and [terms](https://www.exchangerate-api.com/terms) distinguish conversion use from prohibited redistribution of the data and require attention to attribution. The saved response identifies these links. All nine `countries WHERE fx_year=2026` values directly match rates[currency_code] rounded to six places in `data/raw/agent_global_registry/open_er_api_usd_latest.json` (AF, CU, GN, MM, PS, SO, TM, TW, VE). Quarantine the rates, correct the source tier, find independently reusable replacements or leave null, and trace every downstream calculation. Review conversion outputs separately from raw rates.
3. **Country database.** The [upstream license](https://raw.githubusercontent.com/mledoze/countries/master/LICENSE) and manifest identify ODbL 1.0, currently grouped under open_cc. `build_staged.py:614–675` in the same directory selects from `data/raw/agent_global_registry/mledoze_countries_all.json`. All 223 non-INTL country rows match 223 of its 250 records on cca2, cca3, English and Spanish common names, region and subregion. Evaluate substantial extraction and the resulting database under [ODbL §§4.2–4.6](https://opendatacommons.org/licenses/odbl/1-0/), including attribution, share-alike and availability of changes if applicable. Consider a separately compliant component or replacement sources for names and classifications. Do not assume that identifying factual fields resolves database-level obligations.

```sql
WITH g AS (
 SELECT game_id, count(*) AS n,
        countif(url LIKE 'https://www.lotterycorner.com/%') AS lc
 FROM draws JOIN sources_manifest USING(source_id) GROUP BY game_id
)
SELECT sum(lc), countif(lc>0), countif(lc=n), sum(n-lc), countif(n>lc) FROM g
```

As a registry-wide check, 428 open_cc rows use 54 distinct terms strings, 182 open_public_domain rows use 73 and 1,202 public_facts_only rows use 263. Within open_cc, 43 labels lack a match to `(?i)CC[ -]BY|CC0`, including government licenses, software grants and unspecified open access. Of open_public_domain labels, 54 lack `(?i)CC0|public domain`. These counts identify review candidates, not determinations. The seven cross-tier hashes cover 17 entries. Normalize each asset’s exact grant, version, rights holder, scope, permitted actions, evidence date, attribution and distribution decision. Preserve source-specific exceptions. Use needs_review as the default until each proposed asset has evidence.

### P10 · VERIFIED PASS · Remaining view exports and join cardinalities

The four exports at `pipeline/transform/build_database.py:1253–1258` also reproduce. For each, the UTF-8 text returned by `con.execute("SELECT * FROM " + view).df().to_csv(index=False)` equals the file in `data/curated/`. The views v_country_economics, v_game_coverage, v_state_profit_rankings and v_game_profitability_rankings have 224×36, 582×18, 127×21 and 225×21 cells by dimension. Files are country_economics_comparison.csv, game_coverage_summary.csv, state_profit_rankings.csv and game_profitability_rankings.csv respectively. The fifth view v_hardware_vs_uniformity retains 751 distinct analysis IDs, 562 games and 119 codes. Only 417 rows have a nonempty mechanism. Apply M12 and C15 before reusing the outputs.

## 8. Study 3 verification supplement to C09, M08 and C14

I rebuilt the six behavioral features from the ball arrays and used a pseudoinverse and an explicit HC3 covariance sandwich. All 72 published Spearman correlations, sharing ratios including missing values, 68 sets of four conditional slopes and 36 sphere slopes reproduce at reported precision. The maximum absolute discrepancy among 344 per-game p-values is below 5×10⁻¹¹. The 68 conditional models use **55,639** rows. Treating calendar correlations and conditional slopes as separate illustrative families, nominal counts 42/72 and 27/68 fall to 41 and 21 after BH at 5%. This comparison audits the original procedures. Their regime mixing still precludes endorsement.

The pooled N≥35 prefilter includes **89 games, 187,602 draws, 55,914 positive rows**. Removing 58 singletons leaves 87 games, 55,856 rows. sk_euromiliony has 93 observed zeroes in this prefilter, and br_mais_milionaria has no repeated positive cell. Under the published Europe specification, swapping only the Eurojackpot counts to the C14 feed gives **26,866** fitted rows and β=.33467 vs 26,711 and .33669 originally. The one unresolved database null corresponds to a feed zero and cannot change the positive-only fit. The positive count in that game would then satisfy the 25-win threshold. Recompute selection from source rather than freezing the old game list.

For the East & SE Asia conditional model, the direct digit-8 minus digit-4 contrast has β=.19392, full HC3 SE=.07463, two-sided normal-reference p=.00937. Across six such contrasts, the smallest BH q is .05620. This comparison uses the full absorbed leverage in M08. Cross-game dependence, selection and testing other features further limit interpretation.

I also restricted to the same 72 game IDs as the per-game table, applied N≥35 per row, excluded 0 from calendar days and split the documented 2026 South African and Irish transitions before within-cell demeaning. This retains 177,647 rows including 121,936 zeroes. The estimates use the same six regressors, removing cells with fewer than two observations **after** each outcome filter. The first slope is a linear probability coefficient for any winner. The second uses log(1+winners), the third log(winners) among positive draws. Coefficients represent a unit change in the fraction of calendar numbers. All six associations stay positive in this check. These are exploratory fits and remain subject to the source defects and exposure limitations identified above.

|Sphere|Eligible|Zeroes|All rows fitted|Any β|Log(1+w) β|Positive fitted|Log w β|
|---|---:|---:|---:|---:|---:|---:|---:|
|Africa|6617|3329|6617|0.1031|0.1366|3286|0.1526|
|Anglo-Pacific|38855|27355|38854|0.1679|0.2199|11489|0.4039|
|Asia|1172|810|1172|0.3942|0.4104|362|0.2981|
|East & SE Asia|18636|9728|18636|0.1613|0.2435|8907|0.2925|
|Europe|88985|62297|88982|0.1312|0.1874|26672|0.3372|
|Latin America|23382|18417|23382|0.1548|0.1858|4958|0.3224|

<details>
<summary>C09 audit of all 72 game samples before correcting eligibility</summary>

R counts observed regimes. N is the game's observed-winner sample. Fit gives the positive rows in the actual conditional model (0 means unavailable). All and High are group sizes for the original ratio, including zero-winner observations. Min is the observed minimum published calendar fraction. In 30 games a fitted change starting at 0 is extrapolation even at game level. Treat every zero as a recorded value until source adjudication.

|Game|R|N|Zero|Positive|Fit|All|High|Min|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|ar_quini_6|1|2470|2166|304|304|251|631|0.0|
|at_lotto_6aus45|1|3704|1867|1837|1837|338|1033|0.0|
|au_oz_lotto|3|1468|1038|430|430|88|534|0.143|
|au_powerball|3|1466|1029|437|437|354|409|0.0|
|au_saturday_lotto|1|1466|10|1456|1456|136|408|0.167|
|au_weekday_windfall|2|2290|1049|1241|1241|205|632|0.167|
|be_lotto|2|1758|1109|649|649|171|468|0.0|
|bg_toto_5_35|1|1793|416|1377|1377|909|152|0.4|
|bg_toto_6_42|1|1022|988|34|0|139|176|0.167|
|bg_toto_6_49|1|1021|973|48|48|51|411|0.167|
|br_dupla_sena|1|5229|4218|1011|1011|239|2140|0.0|
|br_mega_sena|1|3099|2433|666|666|40|2026|0.0|
|br_quina|1|7192|4538|2654|2654|49|6662|0.0|
|br_timemania|1|2467|2386|81|81|5|2281|0.0|
|ca_lotto_649|4|3981|2046|1935|1935|194|1595|0.0|
|ca_lotto_max|3|1181|942|239|239|37|620|0.0|
|ch_swiss_lotto|2|2184|1924|260|260|258|447|0.167|
|cl_polla_loto|1|494|457|37|37|71|61|0.333|
|cn_dlt|1|2964|525|2439|2439|1451|345|0.2|
|cz_sportka|1|7694|6566|1128|1128|405|2974|0.0|
|de_lotto_6aus49|2|4505|2002|2503|2503|212|1750|0.0|
|es_bonoloto|1|5973|4252|1721|1720|319|2337|0.0|
|es_el_gordo_primitiva|1|636|550|86|86|35|452|0.0|
|es_la_primitiva|2|2137|1527|610|610|114|801|0.0|
|eu_euromillions|3|2008|1556|452|452|161|1296|0.0|
|eu_vikinglotto|4|1743|1071|672|672|111|633|0.0|
|fi_lotto|7|2915|1342|1573|1573|561|381|0.143|
|fr_loto|2|7708|3220|4488|4488|492|3637|0.0|
|fr_super_loto|2|116|57|59|59|10|54|0.167|
|gb_lotto|2|3234|1455|1779|1779|115|1574|0.0|
|gb_thunderball|1|1664|1395|269|269|488|447|0.2|
|gr_tzoker|1|2206|1914|292|292|310|1068|0.0|
|hk_mark_six|3|4288|2979|1309|1309|274|1511|0.0|
|hu_hatoslotto|2|1875|1606|269|269|155|521|0.0|
|hu_otoslotto|1|3642|3510|132|132|11|3469|0.0|
|hu_skandinav_lotto|1|1419|992|427|427|577|32|0.571|
|ie_lotto|2|1467|1311|156|156|105|450|0.0|
|il_lotto|5|1721|1262|459|459|522|232|0.167|
|is_lotto|2|155|102|53|53|29|68|0.2|
|it_superenalotto|1|2975|2931|44|44|2|2695|0.0|
|jp_loto_6|1|2165|619|1546|1546|248|422|0.167|
|jp_loto_7|1|708|365|343|343|190|49|0.429|
|kr_lotto_645|2|1241|0|1241|1241|110|335|0.0|
|mx_melate_retro|1|500|420|80|80|119|35|0.333|
|nz_lotto_powerball|2|911|765|146|146|182|101|0.333|
|pe_gana_diario|1|1075|973|102|102|530|109|0.4|
|pe_la_tinka|5|856|826|30|0|70|286|0.0|
|ph_lotto_642|1|459|393|66|66|68|87|0.167|
|ph_mega_lotto_645|1|462|407|55|55|43|134|0.167|
|ph_super_lotto_649|1|461|430|31|0|24|174|0.0|
|pl_ekstra_premia|1|2751|2537|214|214|1392|235|0.4|
|pl_lotto|1|2448|1601|847|847|143|902|0.0|
|pl_lotto_plus|1|2233|1917|316|316|121|866|0.0|
|pl_mini_lotto|1|7411|4074|3337|3337|1505|2872|0.0|
|pt_totoloto|1|1289|1228|61|61|115|817|0.0|
|sg_toto|2|3047|1366|1681|1636|252|939|0.0|
|sk_loto|1|4126|3926|200|200|221|1550|0.0|
|sk_loto_5_35|1|1611|991|620|620|872|134|0.4|
|tr_super_loto|2|1562|1387|175|175|29|913|0.0|
|us_ma_mass_cash|1|5864|2858|3006|3006|3122|518|0.2|
|us_ma_megabucks|3|3913|3146|767|767|623|870|0.0|
|us_mega_millions|6|2766|2538|228|228|110|2208|0.0|
|us_powerball|7|3897|3515|382|382|213|2906|0.0|
|us_wa_hit_5|2|4411|3707|704|704|1081|1498|0.2|
|us_wa_lotto|3|5241|4712|529|529|279|1945|0.0|
|vn_vietlott_mega_645|1|1404|1267|137|137|101|349|0.167|
|vn_vietlott_power_655|1|1437|1377|60|60|43|782|0.0|
|za_daily_lotto|1|2802|430|2372|2372|1305|386|0.4|
|za_lotto|3|2638|1833|805|805|127|1079|0.0|
|za_lotto_plus_1|2|408|361|47|47|15|216|0.0|
|za_lotto_plus_2|2|348|320|28|0|9|181|0.167|
|za_powerball|1|421|385|36|36|36|277|0.2|

</details>

## 9. Fiscal source reconciliation and remaining report discrepancies

### C19 · CRITICAL · Brazil’s reported winner tax conflicts with both 2024 reports

`pipeline/collectors/agent_w3_state_fiscal_capture/build_state_fiscal_capture.py:765–778` hard-codes br_national_2024 as if the components were reported. I checked the local PDFs directly with `pdftotext -layout`. All values below are millions of BRL. Use the PDF page numbers, which can differ from printed pagination.

|Input|Sales|Social transfer|Winner tax|Combined|Net prizes|
|---|---:|---:|---:|---:|---:|
|Collector|25,908.890|10,240.000|1,860.000|12,100.000|8,800.000|
|`data/raw/agent_w3_game_profitability/br_caixa_df_2024.pdf` p. 21, 2024 column|25,908.891|10,043.754|2,059.566|12,103.320|8,849.718|
|`data/raw/agent_w3_game_profitability/br_caixa_sorte_numeros.pdf` pp. 8, 22|≈25,960|10,043.754 by difference|2,148.668|12,192.422|—|

The first report shows **1,862.872 in the 2023 column**. Neither report supports the stated 2024 split. The second explicitly flags LOTEX in its table. Document the precise scope and reconcile the difference before choosing a basis. On the first report’s basis alone the share is 46.7149%, prize ratio 34.1571% and tax about $382.34M at the collector’s FX, versus 46.7021%, 33.97% in the notes and $345.29M. Offset errors in two components nearly cancel. Reconcile `operator_financials`, `state_fiscal_capture`, `game_profitability_economics`, `uncl_agg_br_caixa` and `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:89` before using this flagship example. The 12 product rows sum to BRL 25,736.9M and exactly 100% in declared shares. In `pipeline/collectors/agent_w3_game_profitability/build_game_profitability.py:2024–2056`, br_caixa_quina_2024 gives 3,600M and 14.22% of 25,960M. The implied share is 13.87%. Separate rounded amounts, share bases and actual vs statutory allocations. Never force reported components to balance.

#### Scope checks supplementing M13, M17 and M18

- **US.** In `data/raw/agent_w3_state_fiscal_capture/`, re-read GS00STATEFIN02.dat inside census_GS00STATEFIN02_lottery.zip for 2024 and row 6 of census_FY2024_STC_Detailed_Table.xlsx. Normalize whitespace in state names and multiply both by 1,000. Z51–Z54 match all 46 US rows, and T00 matches all 45 state denominators. T00 excluding DC is **$1,472,039,413,000** so 100×29,657,386,000/T00 = **2.014714%**, confirming the 2.01% at Wave 3 line 9. The 45-state figure is 2.097%. The 0.9408% stored nationally uses a separate central baseline. Distinguish all three. Sales exclude commissions. Z51−Z52−Z53−Z54 is ±$1,000 in 11 states and the US total, consistent with the precision of source reporting. Replace strict identity claims with a precision check.
- **Italy.** `data/raw/agent_w3_game_profitability/adm_libro_blu_2024_appendice.pdf` pp. 73–74, Table A.56, has €593.53M + €1,806.47M + €1,115.08M = €3,515.08M, plus a separate overall €1,075.44M tax line. The note for it_national_2024 itself acknowledges VLT coverage. Assigning the entire line to lottery increases the displayed ratio from 15.4990% (direct only) to 20.2409%. Get an allocation or publish the components separately. See the same fiscal collector at lines 683–696.
- **Spain.** es_national_2024’s €2,275M + €812M + €315M + €250M = €3,652M, yielding $3.953B and 1.5338% as printed. Its notes identify €250M as the ONCE mandate and a broader withholding base than the two sales entities. Distinguish public-purpose spending from Treasury receipts and require exact annual report pages for the components. No registry match by AEAT/Agencia Tributaria domain was established.
- **Colombia.** Independently summed 180 sales rows and 8,628 transfers in `data/raw/agent_w3_state_fiscal_capture/co_coljuegos_loterias_{sales,transfers}_2024.json`. Remove dollar signs, commas and spaces, then parse as decimals. Totals COP 899,127,026,000 and 257,795,700,967, of which winner tax 58,543,101,415 (22.7091%). However, `parse_colombia_coljuegos_2024` at lines 162–190 classifies every code except 1 and 3 as direct monopoly transfers. This includes COP 2,668,396,228 for permanent betting, 390,332,744 for raffles/promotions and 3,240,000 unknown. Reconcile product scope and the 30 raw sales entity labels against 15 claimed lotteries. Reject unparseable amounts instead of returning 0.
- **Canada.** ca_national_2025 notes combine CAD 6,016.1M gross sales and 6,686.9M GGR. Its 37.2575% is unsuitable as a share of either measure. The blended product flag does not distinguish mixed denominator types. Also exclude it from the unqualified gross-sales comparator.
- **Headings.** `research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:349` still gives 76 dossiers and 201 images vs 100 and 343. `research/WAVE4_GRAND_FINALE_SYNTHESIS.md:169` gives 75 games/39 countries vs the paragraph’s 72/38 and the positive FE fit’s 87 games. Its six sphere country counts sum to 41. The 1960–2026 “70-year” label in Study 2 describes 67 calendar years if counted inclusively. Generate headings and prose from the same sample objects.

## 10. Prioritized remediation matrix

**Release decision — HOLD.** These priorities apply to the proposed repository-wide deposit. An item closes when its stated check passes or the affected asset and all unsupported downstream claims have been excluded from the proposed release and the reduced scope is documented. Retain the original evidence privately. Regenerate the release inventory, denominators, comparisons and reports after every scope change. The responsible functions below are recommendations.

### Blocking work in dependency order

|Order|ID|Severity|Responsible function|Action and evidence required for closure|
|---:|---|---|---|---|
|1|C18|CRITICAL|Rights and collection|Resolve LotteryCorner, ExchangeRate-API and ODbL scope first. Attach a grant, independently sourced replacement or explicit exclusion to every affected release field. Test that rejected bytes and values cannot re-enter through joins or another format.|
|2|C13|CRITICAL|Rights|Resolve all seven conflicting hash groups. Approve an asset-level license schedule including database rights, redistribution, attribution, adaptations and notices. No unresolved asset in Core.|
|3|C11|CRITICAL|Provenance|Classify all 188 unmatched paths, register downloads and trace each released fact to a source version or documented derivation. Require zero unexplained input files and zero broken lineage links.|
|4|C12|CRITICAL|Collection|Reject the four error pages and test content and final publisher URLs for each parser. Provide stable substitutes or remove unsupported records.|
|5|C01|CRITICAL|Data engineering|Resolve 54 references with reviewed mappings, typed exceptions or nulls plus evidence. Run all PK, FK and composite-key checks with a nonzero exit on failure.|
|6|C17|CRITICAL|Draw curation|Exclude the 204 mislabeled Daily Lotto results. Confirm product end and successor names. Demonstrate that no base-game rows remain credited to a discontinued add-on.|
|7|C02|CRITICAL|Draw curation|Verify Georgia sessions by date and prevent reuse of the evening feed as night results. Retain evidence for each reinstated session and review M23 before final draw counts.|
|8|C04|CRITICAL|Rules|Version the five South African products and verify first and last draw dates, play conditions, cascade provisions, price, odds and affected dependencies. All 290 flagged draws must pass the new rules.|
|9|C05|CRITICAL|Rules|Correct Ireland, Arizona and Portugal, resolve Belgium’s source conflict and check every other flagged boundary. Require dated authority for every tested support and explicit exclusions during disputed intervals.|
|10|C07|CRITICAL|Parsing and statistics|Re-extract Argentina from untruncated evidence, including 3533. Tag each drum and each missing state. Reproduce the bonus family after verifying source, role, range and denominator.|
|11|C06|CRITICAL|Statistics|Correct Canadian probability spaces, ordering and lag inputs. Test the six-ball union and restricted digit suffixes on the audited snapshot. Recompute odds, lag and summary tables.|
|12|C03|CRITICAL|Draw curation|Record the difference between confirmed no-winner results, unknowns, fixed-prize payouts and rollovers. Adjudicate source runs and maxima and document inclusion by game.|
|13|C14|CRITICAL|Draw curation|Resolve all 153 Eurojackpot discrepancies and the missing count, retain national and pooled measures separately and review remaining jackpot-record date conflicts. No silent preference for an old zero.|
|14|C19|CRITICAL|Fiscal research|Reconcile CAIXA’s two reported scopes and years in original currency. Reconcile all affected transfers, rates, prize and expiry measures to their cited reports before aggregation.|
|15|C08|CRITICAL|Prize modeling|Certify a disjoint, exhaustive distribution or explicit joint model for each included ticket type. Recheck hit probabilities, reserves and shares, and remove unsupported exact rankings.|
|16|C09|CRITICAL|Econometrics|Define and publish one eligibility ledger or explicitly separate estimands. Verify all cells, date-specific regimes, calendar domains, controls and zero handling. Refit after C03 and C14.|
|17|C15|CRITICAL|Economics|Keep actual turnover and prizes from matched scopes and years separate from assumed RTP. Reproduce all correlations and comparators with coverage flags and observed-only sensitivity.|
|18|C10|CRITICAL|Econometrics|Remove unsupported lockdown and digital protection claims. Verify pre-event covariates, country groups, missing values, exclusions and thresholds before any new causal analysis.|
|19|C16|CRITICAL|Forensic research|Use date and session keys, reconcile three common-key conflicts and all missing keys, and document verification coverage. Require independent mechanism evidence or remove causal verdicts throughout.|

### Required corrections before packaging

|Order|ID|Severity|Responsible function|Acceptance check|
|---:|---|---|---|---|
|20|M01|MAJOR|Schema|Typed curated contracts cover all columns, dates, nullable fields, identifiers, domain restrictions and the distinction from staging.|
|21|M22|MAJOR|Pipeline|Published rebuild uses pinned sources and logged conversions. Staged and final rows reconcile with a disposition for every loss. Review the 19 prize-event exceptions and frequency units.|
|22|M23|MAJOR|Draw curation|Adjudicate the 106 adjacent-date flags by event and source. Mark shared events across markets, preserve sessions and use appropriate dependence controls.|
|23|M02|MAJOR|Draw curation|Resolve or quarantine the 18 same-pool conflicts and classify the 1,817 length discrepancies by component, date and source.|
|24|M03|MAJOR|History|Reconcile launch conflicts, precision of derived dates, scheduled events and scope-specific date limits.|
|25|M04|MAJOR|Accounting|Identify every unknown, embedded tax and statutory zero. Reconcile each fiscal component at stated rounding precision and flag partial totals.|
|26|M17|MAJOR|Accounting|Reconcile exceptional payout flows and fiscal scopes, especially Colombia, Italy, Canada and Spain. Prevent aggregation of incompatible units and vintages.|
|27|M13|MAJOR|Accounting|Prevent nested state, operator and product double counts. Reproduce the three US denominators separately and use one coherent row per price observation.|
|28|M16|MAJOR|Product research|Attach ticket unit, event and date to odds and prices. Separate jackpot pools, annuities, splits, fractions and per-ticket cash.|
|29|M05|MAJOR|Statistics|Test stratified moments, variable-length stopping, passive support and omitted regimes. For the frozen snapshot reconcile all 2,165 observations outside published tests.|
|30|M06|MAJOR|Statistics|Document families and dependence assumptions, test position-specific designs, and calibrate sparse tests with a justified null.|
|31|M07|MAJOR|History and odds|Validate the win event and exact odds for no_extra and historical designs. Compare like cohorts, disclose eligibility and remove unsupported behavioral explanations.|
|32|M08|MAJOR|Econometrics|Reproduce slopes and full absorbed leverage, report sensitivity to clustering, test explicit contrasts and disclose extrapolation.|
|33|M09|MAJOR|Economics|Separate scenario taxation from realized returns. Document reference years, ticket splits and household inference limits.|
|34|M10|MAJOR|Econometrics|Publish analysis rows, trimming and scope switches. Refit same-basis and untrimmed panels with documented clustered inference and years.|
|35|M11|MAJOR|Economics|Eliminate overlapping charity and expiry aggregates, harmonize comparison groups and report actual year coverage, sample counts and uncertainty.|
|36|M12|MAJOR|Hardware|Use one audited comparator definition or clearly labeled alternatives. Verify dates and game-level dependence and document unmatched tests.|
|37|M20|MAJOR|Forensics|Rebuild the four Wave 3 case tables using declared windows and components. Preserve source-specific coverage, exceptions and selection caveats.|
|38|M21|MAJOR|Forensics|Rebuild the four Wave 4 case tables and hardware summary. Match sample, order, date, session, counts, statistics and correction family in every caption.|
|39|M19|MAJOR|Reporting|Generate comparative statistics from the new snapshot. Recheck China, Spain and Italy and label independent evidence that is missing.|
|40|M18|MAJOR|Reporting|Reconcile README, data dictionary, audits, legacy studies and generated reports. No literal headline may contradict its supporting table or imply unsupported worldwide verification.|
|41|M14|MAJOR|Media and rights|Validate each retained attribution and permission. Omit unapproved images, thumbnails, copied descriptions and markup.|
|42|M15|MAJOR|Release engineering|Assemble a versioned, licensed candidate with codebook, methods, limitations, notices, provenance and checksums. Reproduce in a fresh environment using only the declared dependencies. Verify archive contents.|
|43|N01|MINOR|Editorial|Render missingness and small probabilities correctly and align captions, study numbers and sample labels.|

### Regression checks to preserve

|ID|Severity|Repeat on the release candidate|
|---|---|---|
|P01|VERIFIED PASS|Three-format counts, keys and Namibia text handling for all 24 tables.|
|P02|VERIFIED PASS|Draw dates, interval membership, JSON, numerical domains and recorded bounds. Add explicit required-bound coverage.|
|P03|VERIFIED PASS|Gross margin equality and comparable post-tax inequality at published precision.|
|P04|VERIFIED PASS|Full analysis replay, probability adjustment and frequency outputs for every eligible regime.|
|P05|VERIFIED PASS|Conflicts on repeated staged IDs for the checked fields, supplemented by event-level comparisons.|
|P06|VERIFIED PASS|All four generated study reports and 12 analytical exports agree with the corresponding code outputs.|
|P07|VERIFIED PASS|Manifest bytes, hashes and URL checks. Repeat with the separate raw-path and content controls.|
|P08|VERIFIED PASS|Consecutive-year nominal growth and country-year uniqueness.|
|P09|VERIFIED PASS|Every normalized cell across formats and the generated completeness report.|
|P10|VERIFIED PASS|Four view exports and hardware join cardinalities.|

### Scope and reproducibility record

The matrices above count each numbered finding once. Linked evidence, individual rows and alternative estimates are not additional votes. Severity reflects the risk to this proposed deposit. The passes test defined properties of this snapshot. Any replacement sources or exclusions change the expected totals. Keep the prior snapshot as a regression fixture and explain the exact delta.

The repository’s Python 3.12.14 environment used DuckDB 2.0.1. Git alone cannot identify ignored inputs. The following SHA-256 values bind this report to the local evidence.

|File|SHA-256|
|---|---|
|`data/db/lottery_atlas.duckdb`|4fe6fbc2c1cb281f0416e611d40d5684f681ea51632de0a2924db0b47cd06d6b|
|`data/curated/draws.parquet`|63cb0422e198788e31999f0e14c76776e9684480d2d96c64e6981f82dba22974|
|`data/curated/sources_manifest.csv`|cc09377336fe41fc8a533a757fc6c8f89b9757fa5a2aa0ff85276d4467b55651|
|`pipeline/schema.py`|b43946f421056ae36d67fd194e1d841f7c94dbd697eb72b0a89091ce08a5753f|

The final path-by-path rehash found **2,000/2,000** local files exactly accounted for by the union of the 1,812 registered paths and the 188-row private C11 inventory. Their path sets are disjoint. Only the first set is registered in the database. All 24 table comparisons concern stored values. All 179 Python files received static screening, with read-only analysis replay and selected parser and source checks. The entire acquisition pipeline was not rerun because it writes into protected areas. There was no deposit or release build.

The report ledger covers all repository Markdown reports within scope. Reproduction of dynamically generated output checks consistency with the supplied data and code. Neither hard-coded historical claims nor current legal or hardware facts can be authenticated by regenerating Markdown. Treat external assertions without direct evidence, including priority, statutory descriptions, equipment diagnoses and unsourced winner units, as unverified under M18–M21 and C13–C18 as applicable. This audit supplies no global copyright clearance, no blanket certification of original rules and no assurance of independence between feeds. Only a separate, reviewed release candidate and explicit authorization can support publication.
