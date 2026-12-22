# Independent pre-Zenodo audit #2: Lottery Atlas

**Auditor #2** (Claude Opus 5.6, via Devin), 22 December 2026.
**State audited:** Git `121bdfb`; `data/db/lottery_atlas.duckdb`, SHA-256 `4fe6fbc2c1cb281f0416e611d40d5684f681ea51632de0a2924db0b47cd06d6b`.

I did not open `AUDIT_ASTRA_PRE_ZENODO.md`. The only file I wrote in the repository is this one. Queries ran read-only, and rebuilds ran in scratch copies elsewhere.

## 1. Verdict

**Not ready to publish.** I found **5 critical**, **23 major** and **14 minor** problems. **20 checks passed.**

The engineering is sound. Primary keys, file hashes, the rebuild, the finite-population correction and the headline test statistics all hold up. What fails is what the release says about its contents.

| # | Blocker | Size | First step |
| --- | --- | --- | --- |
| C1 | Draws that never took place | 6,089 rows | Delete them |
| C2 | "Verified" winner counts that are placeholders or the wrong count | 13,039 rows (4.3%) | Set to `NULL` or reload |
| C3 | A named man described as convicted; the courts acquitted him | 1 person, 5 more mislabelled cases | Correct before anything is shared |
| C4 | Draws copied from a site whose terms forbid republishing | 1,432,073 rows (47.6%) | Hold out until cleared or re-sourced |
| C5 | Rule regimes that mix two matrices or carry invented start dates | 15 + 91 regimes | Split them; use `NULL` for unknown dates |

**Severity:** `CRITICAL` blocks Zenodo. `MAJOR` must be fixed before Zenodo. `MINOR` is polish. `VERIFIED PASS` means I tested it and it held.

## 2. How to rerun the checks

Run SQL blocks from the repository root. Expected results are in the comments. File names without a folder are unique within `pipeline/`, `docs/` or `research/`.

```python
import duckdb
c = duckdb.connect("data/db/lottery_atlas.duckdb", read_only=True)
c.sql("""<paste query>""").show()
```

## 3. CRITICAL

### C1. 6,089 draws in the table never took place

- **`us_ga_cash_4`** has three draws a day from 2001. Georgia ran two until 12 February 2017, when it [added the third](https://www.galottery.com/en-us/media-center/pressreleaseinput/2017/february/georgia-lottery-adds-extra-drawing-times-to-cash-3-and-cash-4-games.html). That leaves 5,885 surplus "night" rows, of which 5,865 repeat the same day's evening number.
- **`za_daily_lotto_plus`** runs to 21 December 2026, but the game [ended on 31 May 2026](https://za.national-lottery.com/daily-lotto-plus). Its last 204 rows are copies of `za_daily_lotto`.

```sql
SELECT count(*) AS n, sum((n.ticket_number_str = e.ticket_number_str)::int) AS same
FROM draws n LEFT JOIN draws e
  ON e.game_id = n.game_id AND e.draw_date = n.draw_date AND e.draw_id LIKE '%_evening'
WHERE n.game_id = 'us_ga_cash_4' AND n.draw_id LIKE '%_night' AND n.draw_date < '2017-02-12';
-- 5885, 5865   (from 2017-02-12 onwards: 3597 rows, 2 the same)
```

```sql
SELECT p.draw_date >= '2026-06-01' AS after_closure, count(*) AS n,
       sum((p.main_numbers = d.main_numbers)::int) AS same
FROM draws p JOIN draws d ON d.game_id = 'za_daily_lotto' AND d.draw_date = p.draw_date
WHERE p.game_id = 'za_daily_lotto_plus' GROUP BY 1 ORDER BY 1;
-- false 252 0 | true 204 204
```

This breaks Golden Rule 1.

**Fix:** Keep one late draw per day for Georgia before 2017-02-12, and check the 20 days that don't match first. Sources disagree on whether the original late draw was the evening or the night one, so confirm which label to keep. Delete `za_daily_lotto_plus` rows from 2026-06-01 and mark the game as ended. Correct the regime note "Night (2001+)". Add a build check that fails when same-day sessions repeat more often than chance allows.

### C2. 13,039 "verified" winner counts are wrong

`README.md:13` describes 306,217 draws with "verified `jackpot_winners`". These are not counts of jackpot winners:

| Game | Rows | What is stored |
| --- | ---: | --- |
| `br_loteria_federal`, to Feb 2019 and in July 2026 | 5,375 | 0, because the raw file has 0 for every prize tier |
| `hu_otoslotto`, `hu_hatoslotto`, `hu_joker`, to early 1998 | 2,593 | 0, with every tier and payout also 0 in the raw file |
| `pl_mini_lotto`, 1979 to Aug 2011 | 2,450 | 0 winners and a constant 400,000 PLN jackpot for 32 years |
| `br_dupla_sena`, second draw, to June 2016 | 642 | The wrong prize tier: mean 48 "jackpot winners", maximum 420 |
| `tr_sayisal_loto`, 1996–2016 | 593 | 0 for the raw label "Yok", which is not the file's label for a rollover ("Devir") |
| `cn_csl_pl5`, Dec 2004 to Dec 2005 | 362 | 0, with sales also 0 |
| `hk_mark_six`, 1993 to June 1996 | 348 | 0 for 348 draws in a row |
| `jp_numbers_3`, `jp_numbers_4`, to June 1996 | 324 | 0, although prizes were paid |
| `us_mega_millions`, June 2000 to May 2002 | 199 | 0, even when the $325M jackpot of 16 April 2002 was followed by a reset to $5M |
| `eu_eurojackpot` | 153 | Hungary's own winners, stored as the European total |

I scanned all 131 games with winner counts (44 jurisdictions) for implausibly long runs of zeros, then checked the hits against their raw files. `fi_keno` was the one long run that looks genuine: its top tier became 11 out of 11 in 2017.

For Eurojackpot, the database shows 21 winning draws. The official Veikkaus file already in `data/raw/` shows 172.

```sql
SELECT game_id, count(*) AS n, sum((jackpot_winners > 0)::int) AS won
FROM draws
WHERE jackpot_winners IS NOT NULL AND (
      (game_id = 'br_loteria_federal' AND draw_date < '2019-04-03')
   OR (game_id = 'pl_mini_lotto' AND draw_date BETWEEN '1979-01-03' AND '2011-08-27')
   OR (game_id = 'hu_otoslotto' AND draw_date <= '1998-01-03')
   OR game_id = 'eu_eurojackpot')
GROUP BY 1 ORDER BY 1;
-- br 5366 0 | eu 1016 21 | hu 2131 0 | pl 2450 0
```

```sql
SELECT count(*) AS n, round(avg(jackpot_winners), 1) AS mean_w, max(jackpot_winners) AS max_w
FROM draws WHERE game_id = 'br_dupla_sena' AND extra_label LIKE '%2_sorteio%'
  AND draw_date < '2016-06-23' AND jackpot_winners IS NOT NULL;
-- 642, 47.9, 420
```

**Where it goes wrong:**

- `pipeline/collectors/agent_europe_draws/02_parse_and_stage.py:632-672` fills Eurojackpot winners from Hungary's national file. `agent_w2_europe_draws_expansion/02_parse_and_stage.py:1003` then keeps that value instead of the official one.
- `agent_latam_draws/build_and_stage_all.py:148` picks Dupla Sena's second-draw tier by position (index 4), which is wrong for the older prize table.
- `agent_africa_mena_draws/parse_draws.py:466` codes "Yok" as 0. It also codes the 160 draws that name a winner's city as `NULL`, so known wins go missing and known rollovers stay in.
- `docs/DATA_SCHEMA.md:199` has no rule separating "zero" from "not reported".

**Effect:** Study 3's sharing ratios and rank correlations include these zeros (`run_novel_studies.py:272-275`, `:308`), and Dupla Sena's wrong counts enter its pooled regression (M5).

**Fix:** Set the placeholder windows to `NULL`, load Eurojackpot from Veikkaus, and select tiers by description. For Turkey, code only "Devir" as 0. Add a `jackpot_winners_status` column (`reported`, `not_reported`) and a check for implausibly long runs of zeros. `us_wa_lotto` (68 draws, 1984–85) and `fr_loto` (13 draws, 1976) show the same pattern, but I could not confirm them from the raw files.

### C3. The dossier says a man was convicted; the courts acquitted him

`famous_cases_dossier`, case `case_2021_do_operacion_13_live_ball_swap`, has the headline "National Lottery Director convicted in 2023" and names Luis Maisichell Dicent as convicted.

He was [acquitted in March 2023](https://www.diariolibre.com/actualidad/nacional/2023/03/07/dicent-absuelto-de-fraude-en-loteria-condenan-a-ocho/2246952), [again on appeal in March 2024](https://proceso.com.do/2024/03/14/corte-apelacion-ratifica-sentencia-que-dejo-libres-imputados-en-operacion-13/), and [by the Supreme Court in February 2026](https://7segundos.com.do/suprema-corte-confirma-absolucion-de-luis-maisichell-dicent-en-operacion-13/10/02/2026/). Eight other defendants were convicted. A false criminal claim about a living person is a defamation risk, and a published DOI version is hard to withdraw.

Five more rows carry the label `proven_criminal_rigging` without support:

| Case | Problem |
| --- | --- |
| 2012 Mexico, Melate | I found no conviction. A court [ruled the offence time-barred](https://vanguardia.com.mx/noticias/cuatro-implicados-en-fraude-al-melate-no-iran-a-la-carcel-delito-prescribio-segun-tribunal-IL3195947) for four defendants, and [*Reforma*](https://www.reforma.com/acaba-impune-fraude-de-melate-de-110-mdp/ar2795559) reports the alleged organiser died without a verdict |
| 2015 Serbia, ball 21 | Its own text says prosecutors closed the case as a coincidence. It names the director who resigned |
| 2018 China, Welfare Lottery | Its own text says no draw rigging was found. Two of the four names are misspelt: 王素英 is Wang Suying (not "Wang Suyi") and 王云戈 is Wang Yunge (not "Wang Yunhe") |
| 2020 South Africa, NLC | About diverted grants, not draws. The text reports indictments, not convictions |
| 2022 Belgium/France | About money laundering with bought tickets. No rigging, and no single case |

```sql
SELECT case_id, forensic_class, headline_stat FROM famous_cases_dossier
WHERE case_category = 'proven_criminal_rigging' ORDER BY year;
-- 15 rows, including the six above
```

**Fix:** Correct the Dominican case at `agent_w3_famous_cases_and_experiments/famous_cases_data.py:737-762`. Replace the single label with two fields, `allegation_type` and `legal_outcome` (convicted, acquitted, no verdict, closed), each with a court or press source. Have a person check every row that mentions a crime. `HISTORICAL_AND_ACADEMIC_SYNTHESIS.md:83` repeats the "insider rigging" class.

### C4. 47.6% of the draws come from a site that forbids republishing them

LotteryCorner supplies 1,432,073 rows across 142 games. [Its terms](https://www.lotterycorner.com/terms-and-conditions) say: "The results published on Lottery Corner may not be republished without written consent from Lottery Corner." They also bar derivative works. The manifest records these sources as "Public Draw Results (Facts…)", so the restriction is invisible.

[Magayo's terms](https://www.magayo.com/site-terms) (44 sources, 1,357 draws) allow only "personal and non-commercial use". I could not find terms for LotteryExtreme (226,716 draws).

```sql
SELECT count(*) AS n, count(DISTINCT game_id) AS games,
       round(100.0 * count(*) / (SELECT count(*) FROM draws), 1) AS pct
FROM draws JOIN sources_manifest m USING (source_id) WHERE m.url LIKE '%lotterycorner.com%';
-- 1432073, 142, 47.6
```

`.zenodo.json:14` would license everything as CC BY 4.0. `README.md:70` argues that results are uncopyrightable facts. That may be right for copyright, but site terms can bind as a contract, and CC BY 4.0 also licenses UK/EU database rights you may not hold. This needs a copyright office or a lawyer; I can't settle it.

**Fix:** Leave these rows out of the deposit for now, and ship their source URLs and collectors instead. Then re-source the games from the state lotteries, or get written permission. Record each site's real terms in `license_or_terms`, as Golden Rule 3 requires.

### C5. 15 regimes mix two matrices, and 91 have invented start dates

Golden Rule 2 says different matrices are never pooled. In 15 regimes they are, which puts 1,400 draws under the wrong pool size and odds.

| Regime | Missed change | Draws affected | Confirmed by |
| --- | --- | ---: | --- |
| `be_lotto_r01` | 6/40 → 6/42, spring 1983 | 273 | [L'Avenir](https://www.lavenir.net/actu/societe/2011/06/29/le-lotto-en-quelques-chiffres-NBQ7JGZ33JED3HPYWL3ARM4SGM/) |
| `pt_totoloto_r01` | 6/45 → 6/47 (1988) → 6/49 (May 1990) | 267 | [Esfera da Sorte](https://www.esferadasorte.pt/jogos/totoloto/) |
| `us_ne_pick_5_r01` | 5/35 → 5/38, Sept 2001 | 204 | [Lottery Lab](https://www.thelotterylab.com/results/nebraska/pick5/rules) |
| `us_il_lotto_r04` | 6/48 → 6/52, 14 Apr 1999 | 129 | [Wikipedia](https://en.wikipedia.org/wiki/Illinois_Lottery) |
| `us_az_the_pick_r05` | 6/44 → 6/40, 15 June 2026 | 82 | [Lottery.net](https://www.lottery.net/news/arizona-lottery-to-roll-out-several-game-changes-in-june) |
| `za_lotto_r03`, `za_lotto_plus_1_r03`, `za_lotto_plus_2_r02` | 6/58 → 6/52, 1 June 2026 | 58 each | [The South African](https://www.thesouthafrican.com/lotto-results/sizekhaya-lottery-now-live-heres-whats-new-june-2026/) |
| `za_powerball_r02`, `za_powerball_plus_r02` | PowerBall 1–20 → 1–16, 1 June 2026 | 58 each | Same |
| `ie_lotto_r05` | 6/47 → 6/45, 5 Sept 2026 | 47 | [The Journal](https://www.thejournal.ie/beginning-of-a-new-era-as-national-lottery-to-drop-two-balls-from-september-7120797-Aug2026/) |
| `mt_super_5_plus_r01` | 5/45 → 5/49, July 2025 | 43 | Data only |
| `py_mega_pozo_r01`, `py_mega_chance_r01`, `py_mega_revancha_r01` | 6/40 → 6/36, Oct 2026 | 65 | Data only |

```sql
WITH cut(regime_id, cut) AS (VALUES
  ('be_lotto_r01','1983-04-30'), ('pt_totoloto_r01','1990-05-19'), ('us_ne_pick_5_r01','2001-09-24'),
  ('us_il_lotto_r04','1999-04-14'), ('us_az_the_pick_r05','2026-06-15'), ('za_lotto_r03','2026-06-01'),
  ('za_lotto_plus_1_r03','2026-06-01'), ('za_lotto_plus_2_r02','2026-06-01'), ('za_powerball_r02','2026-06-01'),
  ('za_powerball_plus_r02','2026-06-01'), ('ie_lotto_r05','2026-09-05'), ('mt_super_5_plus_r01','2025-07-11'),
  ('py_mega_pozo_r01','2026-10-05'), ('py_mega_chance_r01','2026-10-05'), ('py_mega_revancha_r01','2026-10-08'))
SELECT regime_id, draw_date >= cut AS after, count(*) AS n,
       max(list_max(from_json(main_numbers, '["INT"]'))) AS max_main,
       max(list_max(from_json(nullif(bonus_numbers, ''), '["INT"]'))) AS max_bonus
FROM cut JOIN draws USING (regime_id) GROUP BY ALL ORDER BY 1, 2;
-- e.g. be_lotto_r01: 273 draws with max 40, then 2422 with max 42
```

`jm_svl_lotto_r01` also declares 6/39, but [the operator says 6/38](https://supremeventures.com/game/lotto/) and 39 never appears in 159 draws.

Separately, 91 regimes start on `1995-01-01` although their first draw is from 2020 or later. The date is typed into `agent_w4_world_new_countries_draws/04_parse_and_stage.py:979` and `:1059`. Golden Rule 1 calls for `null` here.

```sql
SELECT count(*) FROM game_rule_regimes r WHERE effective_from = '1995-01-01'
  AND (SELECT min(draw_date) FROM draws d WHERE d.regime_id = r.regime_id) >= '2020-01-01';
-- 91
```

Splitting the regimes changes no false-discovery result, so the headline census survives. The "exact historical windows" (`README.md:18`) and "100% regime-matched" (`README.md:13`) claims do not.

**Fix:** Split the 15 regimes, correct Jamaica, and set unknown start dates to `NULL`. Add a build check for balls that first appear, or stop appearing, implausibly far into a regime.

## 4. MAJOR

### M1. "0 foreign-key violations" is false

There are 54 orphan references. `pipeline/validate.py:48-66` never checks `historical_timeline` or `macro_indicators_ppp`, and line 55 exempts `gb_premium_bonds` by name.

```sql
SELECT (SELECT count(*) FROM historical_timeline t ANTI JOIN games g USING (game_id) WHERE t.game_id <> '') AS timeline_games,
       (SELECT count(*) FROM historical_timeline t ANTI JOIN operators o USING (operator_id) WHERE t.operator_id <> '') AS timeline_operators,
       (SELECT count(*) FROM macro_indicators_ppp ANTI JOIN countries USING (iso2)) AS macro_countries,
       (SELECT count(*) FROM draw_hardware_and_rng ANTI JOIN games USING (game_id)) AS hardware_games;
-- 17, 35, 1, 1
```

Most are old aliases: `it_lotto` (9), `us_mega_millions` used as an operator (10), `br_caixa` (6), `au_the_lott` (6), `za_national_lottery` (6). Another 23 `draw_statistics.regime_id` values (`*_all_terminaciones`) are made up by the code and not documented.

**Fix:** Pass the timeline through `_canon_game` and `_canon_op`, add `JG` and `gb_premium_bonds`, and have the validator loop over a declared list of keys.

### M2. `v_country_economics` adds figures on different accounting bases

`build_database.py:1165` takes sales from gross-basis operators only, but lines 1170–1172 add good causes from both gross and net-revenue operators. Prizes plus good causes therefore exceed sales in two countries.

```sql
SELECT iso2, round(gross_sales_usd/1e9, 2) AS gross_bn, round(ggr_revenue_usd/1e9, 2) AS ggr_bn,
       round(100 * (total_prizes_usd + total_good_causes_usd) / gross_sales_usd, 1) AS pct_of_sales
FROM v_country_economics WHERE gross_sales_usd > 0 AND ggr_revenue_usd > 0;
-- CA 4.19 4.78 137.0 | AU 0.83 2.3 216.9
```

Country sales also disagree with `state_fiscal_capture`: Vietnam by 15.8×, Australia 8.0×, Canada 2.2×. Vietnam is low because its main operator is flagged as an aggregate (`build_database.py:132`) and dropped. `_infer_accounting_basis` (`:425-433`) also defaults to `GROSS_SALES` when the notes don't say; 34 such rows mention revenue or GGR. In `operator_financials` itself, 83 aggregate rows sit beside their components, so an unfiltered sum counts them twice.

**Fix:** Give each country row one basis and separate good-cause columns. Count Vietnam's XSKT as an operator. Assert prizes plus good causes ≤ sales. Document `is_aggregate_entity`.

### M3. "Pure lottery" and "blended" labels contradict each other in 16 countries

`build_database.py:135` hard-codes six blended countries (PL, NL, NO, HU, AR, SG). The macro panel and `state_fiscal_capture` disagree with it for AT, CA, CH, CI, DK, FI, FR, GR, JM, MA, MT, NL, PL, SE, SN and US. Canada, France and the US sit in Study 4's "pure" core while labelled blended elsewhere.

```sql
SELECT v.iso2, v.includes_blended_casino_sports AS view_blended, s.scope_flag AS capture,
       (SELECT string_agg(DISTINCT scope_flag, '|') FROM macro_shock_longitudinal_panel p WHERE p.iso2 = v.iso2) AS panel
FROM v_country_economics v LEFT JOIN state_fiscal_capture s
  ON s.iso2 = v.iso2 AND s.jurisdiction_level = 'national'
WHERE v.iso2 IN ('CA','FR','US','NL','PL') ORDER BY 1;
-- CA, FR and US are not blended in the view, but blended in the panel or in state_fiscal_capture;
-- NL and PL are blended in the view, but pure_lottery in the panel
```

**Fix:** Keep one scope table and join to it everywhere.

### M4. "Double regressivity" depends on Brazil, which is taxed twice

Study 4 has 21 countries. Removing Brazil changes the result:

| Income inequality against | With Brazil | Without Brazil |
| --- | --- | --- |
| Payout before tax | r = −0.505, p = 0.019 | r = −0.330, **p = 0.155** |
| Payout after tax | r = −0.648, p = 0.0015 | r = −0.507, p = 0.022 |

Brazil's 34% payout is already net of its 30% withholding, by its own source note. `build_database.py:1184` deducts the 30% again, giving 23.8%. Brazil's Cook's distance is 0.54 before tax and 0.66 after, against a usual cutoff of 0.19. The pre-tax rank correlation is not significant even with Brazil (ρ = −0.31, p = 0.17). Thailand, Vietnam and the Philippines use nominal payouts, with 0% observed prize coverage. `README.md:48` quotes only the after-tax figure and doesn't say so.

```sql
SELECT corr(gini_index, weighted_rtp_pct) AS r_all,
       corr(gini_index, weighted_rtp_pct) FILTER (WHERE iso2 <> 'BR') AS r_without_brazil, count(*) AS n
FROM v_country_economics WHERE accounting_basis = 'GROSS_SALES' AND gini_index IS NOT NULL
  AND weighted_rtp_pct IS NOT NULL AND NOT includes_blended_casino_sports;
-- -0.505, -0.330, 21
```

**Fix:** Convert Brazil to a gross payout, use observed payouts only, report leave-one-out results, and call the finding exploratory.

### M5. Study 3 (number choice) overstates what it shows

- **One-country "spheres".** "Africa" is South Africa and "Asia" is Israel.
- **Standard errors.** Draws within a game aren't independent, but `run_novel_studies.py:353` uses HC3. Clustering by game moves Africa from p = 0.012 to **p = 0.086**. The other multi-game spheres stay significant.
- **Selection.** Line 341 keeps only draws with at least one winner. A Poisson model that includes zeros gives larger effects in every sphere once C2 is fixed (Europe 2.75× against the published 1.40×). The published multipliers therefore understate the effect and can't be compared across spheres.
- **Dupla Sena.** Dropping its wrong counts (C2) moves Latin America's coefficient from 0.321 to 0.375.
- **Pooled matrices.** Lines 272–275 compare draws across regimes. `us_ma_megabucks` falls from 41.05 to 6.25 when regimes are kept apart.

Two expected objections turn out not to matter. Correcting the degrees of freedom for the fixed effects changes standard errors by under 3%. Leaving out jackpot size costs precision but doesn't bias the estimate, because the drawn numbers are random.

**Reproduce:** at line 353 use `cov_type="cluster", cov_kwds={"groups": spos_fe["game_id"].astype("category").cat.codes}`.

**Fix:** Use the zero-inclusive model with clustering, name single countries as countries, and compute ratios within regimes.

### M6. The Lottery Gini is invalid for nine games and wrong for the top-ranked one

- **Bets treated as prize tiers.** Nine of the 29 `fixed_table_exact` games list alternative bets. Adding them up implies paying back 100–272% of the stake.
- **Missing jackpots.** `nl_staatsloterij` ranks as the world's most equal lottery (0.549) because `run_novel_studies.py:33` drops tiers with no odds. Those are its €7.5M, €1M and €100k prizes.
- **Overlapping tiers.** `es_el_nino` is published with a 37.9% hit rate. Simulating its official prize structure, where one ticket can win several, gives 32.3%. Its Gini moves from 0.782 to 0.828.
- **Silent rescaling.** Eleven `pool_share_exact` games have shares adding to 51–93%, and the code stretches them to 100% without a flag.

```sql
SELECT game_id, round(100 * sum(fixed_prize_local / odds_denominator) / any_value(ticket_price_local), 1) AS implied_payout_pct
FROM prize_tiers WHERE game_id IN
  (SELECT game_id FROM read_csv('data/curated/lottery_gini_index.csv') WHERE calc_method = 'fixed_table_exact')
GROUP BY 1 HAVING implied_payout_pct >= 99.95 ORDER BY 2 DESC;
-- mt_lotto 272.1, pr_pega_4 247, be_pick_3 206, it_lotto_ruote 200.2, pr_pega_3 146, ua_loto_triyka 146,
-- ci_loto_bonheur_5_90 133.6, gh_national_weekly 123.5, pr_pega_2 100
```

**Fix:** Drop bet-menu games, refuse to compute when a top tier lacks odds, and handle overlapping tiers explicitly.

### M7. The "70-year jackpot fatigue" series doesn't show escalation

The published table (`jackpot_fatigue_by_decade.csv`) has median odds of 3.26M in 1980, 5.25M in 1990 and 3.84M in 2026. Three things distort it:

- 77 of the 227 games "active in 2000" carry the invented 1995 date (C5). Without them the 2000 median is 6.89M, not 3.27M.
- Passive raffles are included in a series described as matrix lotteries, and they make up 21 of its 29 games in 1960. That is why the 1960 median is exactly 100,000.
- Odds are defined inconsistently. `ar_loto_plus` appears as a 25× "rollback" only because one regime counts bonus balls and the next doesn't. `no_extra` contributes odds of 9.6 × 10¹⁶.

Following the 54 matrix games that were active in 1990, the median rises from 8.9M to 14.0M by 2010 and is flat afterwards.

**Fix:** Use one jackpot definition, exclude raffles and unknown dates, and lead with the fixed cohort. `NOVEL_EMPIRICAL_STUDIES.md:67` says 455 regimes; the query returns 604.

### M8. The recession and COVID claims go beyond the regressions

- **2009.** The +7.84 pp holds GDP growth constant. Without that control the 2009 effect is **+0.91 pp (p = 0.72)**. It means sales fell less than GDP predicts, not that they rose. "Lipstick cushion" (`README.md:44`) should say so.
- **Trimming.** The model drops 10 rows with changes above 60%, seven of them Chinese. With them back in, neither the GDP coefficient (2.09, p = 0.16) nor the 2009 coefficient (+4.34, p = 0.37) is significant.
- **COVID.** `run_wave4_studies.py:133` removes Taiwan from the low-digital group by name. Taiwan grew 11%. Including it moves that group's median from −18.9% to −7.4%. The group difference isn't significant either way (one-sided p = 0.13 without Taiwan, 0.38 with it), though the report calls it a "stark lockdown divide".
- **COVID text.** `WAVE4_GRAND_FINALE_SYNTHESIS.md:18` omits Belgium (−1.0%) from the digital group and Ireland (+4.2%) from the other. It adds Italy, which has no digital share on file, and calls Hong Kong blended although the data says `pure_lottery`.

**Reproduce:** remove `real_gdp_growth_pct` from `x_cols` at `run_wave4_studies.py:72`.

**Fix:** State the conditional meaning, show untrimmed results, drop the Taiwan exclusion or justify it in the text, and report the test.

### M9. Generated reports contain typed-in numbers

These reports say they are computed from the database, but the code holds the figures as text:

| Where | Typed in | Live value |
| --- | --- | --- |
| `run_wave3_studies.py:525` | Draw games make 2.0× the profit of scratch cards ($27.90B vs $13.89B) | 1.9× ($30.12B vs $16.00B) |
| `run_wave3_studies.py:526` | Daily digits margin 40.20% | 39.68% |
| `run_wave3_studies.py:462` | 20 canonical tables | 24 |
| `run_wave4_studies.py:394` | Charities convert "+13" points more | +15.95 from its own medians; +10.6 against total state capture |
| `run_wave4_studies.py:374` | $3.12B–$3.97B unclaimed "every single year" | The US part is a [2013–2017 press figure](https://www.foxbusiness.com/features/the-lotterys-hidden-secret-billions-in-unclaimed-prizes); the rest mixes other years |
| `run_wave4_studies.py:423` | 39 countries, 75 games | 38 and 72, printed two lines later |

```sql
SELECT product_category, round(sum(annual_sales_usd)/1e9, 2) AS sales_bn, round(sum(net_state_profit_usd)/1e9, 2) AS profit_bn
FROM game_profitability_economics WHERE product_category IN ('draw_lotto','instant_scratch','sports_betting') GROUP BY 1 ORDER BY 1;
-- draw_lotto 83.28 30.12 | instant_scratch 88.41 16.0 | sports_betting 104.96 13.27
```

**Fix:** Compute every figure. Date the unclaimed-prize total as a mixed-year estimate.

### M10. The reports leave out rejections found by the project's own tests

- **Sum of balls.** Three regimes survive false-discovery control. `STATISTICAL_AND_COMPARATIVE_FINDINGS.md:17` says only "80/728 at nominal p < 0.05".
  - `it_lotto_ruote_r01` (1939–2005): z = +6.12, q = 7 × 10⁻⁷. Too many 81–90s, mostly in the 1970s–1990s and in the first ball drawn.
  - `fi_lotto_r03` (1980–86, 275 draws): z = −5.76, q = 3 × 10⁻⁶. Too many low numbers.
  - `cn_dlt_r01`, already known.
- **Bonus drum.** Line 39 is headed "0 FDR Rejections", but line 43 shows `ar_loto_plus_r02` rejecting (χ² = 494.6). The cause is placeholder zeros (M14), so "0 scraper artifacts" (`README.md:49`) is true only for main balls.
- **Leftover excess.** 9.3% of tests fall below p = 0.05. Setting aside the nine confirmed games, it is still 8.2% (61/742, p = 0.0001), and 7.6% (p = 0.0015) after removing duplicates and splitting regimes. No report discusses this.
- **"Lone extreme".** Line 60 says `cn_dlt` "stands completely apart". Four regimes have smaller p-values.

```sql
SELECT regime_id, sum_mean_z, sum_mean_p FROM draw_statistics WHERE sum_mean_p < 2e-4 ORDER BY sum_mean_p;
-- it_lotto_ruote_r01 6.121 | fi_lotto_r03 -5.755 | cn_dlt_r01 4.287
```

**Fix:** Publish the sum, lag and bonus rejections with their q-values. Italy and Finland each rest on one source, so confirm them elsewhere before interpreting them.

### M11. "All nine anomalies are dual-source verified": I could confirm six

| Game | Second source | My recount |
| --- | --- | --- |
| `cn_dlt` | 500.com | **962/962**, from a fresh download. That file is not in `data/raw/` or the manifest |
| `lt_jega` 2006–09 | loterijos.net | **1,252/1,252** |
| `de_spiel_77` | dielottozahlende.net | **1,278/1,278** |
| `ca_quebec_banco` | Loto-Québec, 10 sampled years | **3,653/3,653** |
| `ua_keno` | lotorezultaty.com.ua | **9,385/9,386** |
| `ca_ontario_daily_keno` 2020–25 | lottonumbers.com | **4,371/4,372** matched dates |
| `lv_keno` | latloto.lv | **Can't be checked.** 21 draws, 0.3% of the window |
| `au_super_66` | Newspaper archive, 2010 mirror | **Can't be checked** for the anomaly years: 3 draws, one of which differs (542164 vs 542161). The main data do come from the official API |
| `ci_loto_bonheur_5_90` | None | Official API only |

The Latvian and Australian "verification logs" are results typed into `agent_w3_hardware_rng_and_forensics/build_hardware_registry_and_manifest.py:1546-1576`. The script writes them to JSON, and the manifest then lists them under the latloto.lv and Trove URLs with a SHA-256. No page or ball values were kept. I can't tell whether the checks were done; latloto.lv blocked my own attempt.

**Fix:** Archive the source pages for 500.com, Latvia and Australia and compare them in code. Until then, label Latvia, Australia and Ivory Coast single-source. Remove hand-written logs from the source manifest. Correct "all nine" at `WAVE4_GRAND_FINALE_SYNTHESIS.md:202`.

### M12. Some of the "clean controls" are not clean

- **Ontario.** `WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:238` calls 2015–2019 uniform because each year's p is 0.03–0.11. Pooled, p = **1.3 × 10⁻⁸** (3,601 draws). The anomaly started before 2020.
- **Spiel 77, control 4.** `WAVE4_NEW_ANOMALIES_FORENSICS.md:102` lists 289 twos and 282 nines against 282 expected. The database has **264 and 253**. The same two digits are still low after the studio move (z = −2.2). Control 3's counts (line 101) are also off: 886/853 against 859/912.
- **Ivory Coast.** Controls 1 and 3 overlap: 1,602 of control 1's 9,113 draws are Ghanaian, and 1,577 of those match Ghana's own results. LONACI's own classic draws alone (7,511) are still uniform (p = 0.76), so the conclusion holds.
- **"8 of the 9" on physical machines.** `WAVE4_GRAND_FINALE_SYNTHESIS.md:201` names two digital cases in the same sentence.

```python
import numpy as np, json
from scipy import stats
def joe(where, N, k):   # Joe (1993) corrected chi-square
    x = np.array([json.loads(m) for (m,) in c.execute(f"select main_numbers from draws where {where}").fetchall()])
    f = np.bincount(x.ravel(), minlength=N + 1)[1:]; e = len(x) * k / N
    q = ((f - e) ** 2 / e).sum() * (N - 1) / (N - k)
    return len(x), round(q, 1), stats.chi2.sf(q, N - 1)
print(joe("game_id='ca_ontario_daily_keno' and draw_year between 2015 and 2019", 70, 20))   # 3601, 155.3, 1.3e-08
```

**Wording.** The framing is mostly careful. Ivory Coast in particular is labelled "needs investigation" and says outcomes can't distinguish causes. Replace the exceptions: "Smoking-Gun" (`WAVE3_ANOMALY…:131`, `WAVE4_NEW…:89`), "mathematically impossible" (`WAVE3_ANOMALY…:21`), "definitively rules out" (`:43`) and "points unambiguously" (`WAVE4_NEW…:116`). Draw results alone can't establish a physical mechanism.

### M13. The credit to Zhang (2026) uses the wrong DOI

`generate_findings_report.py:228` and `run_wave3_studies.py:593` cite `10.5281/zenodo.23553949` for the `cn_dlt` bias. The project's own files identify that as Zhang's *Double Colour Ball* deposit (`ACADEMIC_LITERATURE_W2_EXPANSION.csv:160`). The Super Lotto deposit is **`10.5281/zenodo.23578009`** (line 143 of the same file). The error reaches `STATISTICAL_AND_COMPARATIVE_FINDINGS.md:60` and `WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md:232`. The dossier has it right.

The same paragraph ends the window at draw 13100. The 962 draws run through draw 13101 (31 August 2013); there are 961 through 13100.

**Fix:** Change the DOI in both scripts and regenerate. Zenodo blocked my request, so open both records before publishing.

### M14. Several draw fields don't mean what the schema says

- **`ca_western_lightning_lotto`:** from 30 September 2025 the source sorts all six balls and puts the largest in the bonus field. `run_statistics.py:64-65` knows this and works around it, but the table isn't fixed. It also causes an undisclosed lag-1 rejection (z = −7.7).
- **`ar_loto_plus_r02`:** 1,272 of 1,650 rows have no bonus, and 167 of the other 378 are 0.
- **`jackpot_local`:** appears to hold each winner's share in 7 games and the total or advertised jackpot in 28. Nothing says which.
- **Bonus counts differ from the regime:** `es_bonoloto_r02` (285 rows), `do_leidsa_loto_mas_r02` (149), `hr_loto_7_r01` (76). `uz_super_lotto` declares a 1–40 bonus from the main drum, but all 107 values are 1–20 and 17 repeat a main ball.
- **Ghana dates:** 304 of 3,303 weekday-named draws fall on the wrong weekday, such as a "Fortune Thursday" on a Friday.

```sql
SELECT draw_date >= '2025-09-30' AS new_format, count(*) AS n,
       sum((CAST(json_extract(bonus_numbers, '$[0]') AS INT) > CAST(json_extract(main_numbers, '$[4]') AS INT))::int) AS bonus_is_largest
FROM draws WHERE game_id = 'ca_western_lightning_lotto' GROUP BY 1 ORDER BY 1;
-- false 517 77 | true 426 424
```

```sql
SELECT count(*) AS n, sum((dayofweek(CAST(draw_date AS DATE)) <> CASE game_id WHEN 'gh_monday_special' THEN 1
  WHEN 'gh_lucky_tuesday' THEN 2 WHEN 'gh_midweek' THEN 3 WHEN 'gh_fortune_thursday' THEN 4
  WHEN 'gh_friday_bonanza' THEN 5 ELSE 6 END)::int) AS wrong_day
FROM draws WHERE game_id IN ('gh_monday_special','gh_lucky_tuesday','gh_midweek','gh_fortune_thursday','gh_friday_bonanza','gh_national_weekly');
-- 3303, 304
```

**Fix:** Flag Lightning Lotto rows as sorted with the bonus unknown. Set Argentina's placeholders to `NULL`. Add `jackpot_basis`. Correct the bonus regimes. Compare Ghana's dates with a second source.

### M15. 23,249 rows repeat a draw that is already in the table

That is 0.8% of rows, including C1. Many are real shared draws, but nothing marks them:

- Iowa's Pick 3 and Pick 4 [used Illinois's numbers until April 2014 and Indiana's from 2017 to 2022](https://www.lotterypost.com/news/342750) (13,401 rows).
- Cyprus and Greece share Extra 5; Bosnia and Serbia share Loto 7/39.
- Ivory Coast and Nigeria carry Ghana's draws.
- Caribbean games are sold on several islands.

"3,008,348 draws" is therefore a count of records. Shared rows also appear as separate tests in the uniformity census.

In 20 other games, 93 rows repeat the previous few days' result when fewer than one repeat would be expected. `us_md_bonus_match_5` has 26.

```sql
SELECT a.game_id, count(*) AS n, sum((a.ticket_number_str = b.ticket_number_str)::int) AS same
FROM draws a JOIN draws b ON b.game_id = replace(a.game_id, 'us_ia', 'us_il') AND b.draw_date = a.draw_date
 AND split_part(b.draw_id, b.draw_date || '_', 2) = split_part(a.draw_id, a.draw_date || '_', 2)
WHERE a.game_id IN ('us_ia_pick_3', 'us_ia_pick_4') AND a.draw_date < '2014-04-16' GROUP BY 1 ORDER BY 1;
-- us_ia_pick_3 5741 5738 | us_ia_pick_4 3834 3830
```

**Fix:** Add `shared_draw_group_id` and `is_primary_record`, test only primary rows, and report both totals. Check the 93 repeats against official results.

### M16. The licence labels don't support a single CC BY 4.0 release

- 267 of the 428 `open_cc` sources are **CC BY-SA**, which can't be re-released as CC BY.
- 173 of the 343 images are CC BY-SA. Only their metadata is stored, which is fine as long as the files stay out.
- 19 `open_public_domain` sources aren't public domain: UK and Korean government licences that require attribution, an MIT-licensed feed, and annual reports.
- There is no `LICENSE` file, although `README.md:69` promises MIT for code and CC BY 4.0 for data.

```sql
SELECT count(*) AS open_cc, sum(regexp_matches(license_or_terms, 'BY-SA')::int) AS share_alike,
       (SELECT count(*) FROM archival_media_manifest WHERE license_short LIKE '%BY-SA%') AS sa_images
FROM sources_manifest WHERE zenodo_tier = 'open_cc';
-- 428, 267, 173
```

**Fix:** Add an `open_cc_by_sa` tier, reclassify the 19, and follow the matrix in section 8.

### M17. 188 raw files (125 MB) are missing from the manifest

Of these, 124 belong to `agent_w4_macro_longitudinal_recession_panel`, including operator annual reports. Golden Rule 3 requires every raw file to be registered.

```python
import os
reg = {r[0] for r in c.execute("select local_path from sources_manifest").fetchall()}
missing = [os.path.join(d, x) for d, _, fs in os.walk("data/raw") for x in fs
           if x != ".DS_Store" and os.path.join(d, x) not in reg]
print(len(missing), sum(map(os.path.getsize, missing)) / 1e6)   # 188, 125.0
```

**Fix:** Register them, and have the validator check disk against manifest as well as manifest against disk.

### M18. A quarter of the evidence links are only homepages

1,443 of 5,679 rows in 17 fact tables cite nothing more specific than a homepage, so readers can't check the figure. The worst are `lottery_regulation_and_governance` (131/152), `participation_and_demographics` (62/78), `draw_hardware_and_rng` (194/262), `ticket_price_history` (171/336) and `state_fiscal_capture` (60/127).

Of 1,265 URLs I tested, 30 returned 404 and about 21 no longer resolve. Another 127 returned 403, which is usually bot blocking.

```sql
SELECT count(*) AS n, sum(regexp_matches(source_url, '^https?://[^/|]+/?$')::int) AS homepage_only
FROM lottery_regulation_and_governance;
-- 152, 131
```

**Fix:** Replace homepages with the exact page or document, add an archive.org copy for each, and downgrade rows that can't be sourced.

### M19. Following the README on a fresh clone wipes the data

`data/staged/` is ignored by Git, so a clone has nothing to build from. I cloned the repository and ran the first README command. It exited with code 0 and replaced 27 curated CSVs with header-only files, deleting more than 10,000 lines. `validate.py` then reported zero orphans and also succeeded. It contains no assertions and never returns a failure code.

There is no dependency file either. The working versions are Python 3.12.14, duckdb 2.0.1, pandas 3.1.2, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0, pyarrow 27.0.0 and tabulate 0.10.0.

**Fix:** Stop the build if staged data is missing or a table is empty. Include `data/staged/` (69 MB) in the deposit, after applying C4. Add pinned requirements. Make the validator exit non-zero on any failure.

### M20. Release files are missing or incomplete

- **Missing:** `LICENSE`, `CODEBOOK.md`, a checksum file and dependency pins.
- **Undocumented columns:** `draws.regime_id`, `accounting_basis`, `is_aggregate_entity`, and all 51 columns of `draw_statistics`. `cultural_traditions_catalog` and `archival_media_manifest` list no columns; `civic_projects_funded` lists 2 of 14.
- **Undocumented objects:** `ball_frequencies`, `terminaciones_statistics` and all five views.
- **Versions disagree:** `0.1.0-draft` in `.zenodo.json`, `0.1.0-dev` in `CITATION.cff`.

**Fix:** Generate the codebook from the database so it can't drift, with type, unit and null meaning for each column. Use one version number.

### M21. Documents contain stale or contradictory numbers

Section 7 lists each one with its live value.

### M22. Private winners are named

Six `jackpot_records` rows name individual winners, one with their age, and a seventh names a shop owner. The names add nothing to the analysis, and UK/EU data-protection law covers them even when the press has published them.

```sql
SELECT count(*) FROM jackpot_records WHERE record_id IN ('us_powerball_2022-11-07', 'us_powerball_2019-03-27',
  'us_powerball_2017-08-23', 'us_powerball_2023-02-06', 'us_powerball_2021-10-04', 'us_powerball_2023-07-19',
  'ru_russian_lotto_2020-01-01');
-- 7 (see the notes and winner_location columns)
```

**Fix:** Remove these names. In the dossier, keep names only where a documented public role or court outcome justifies them.

### M23. `jackpot_records` disagrees with `draws`

Winner counts differ on 24 record draws. In 21 of them `draws` says nobody won; 13 of those are Eurojackpot (C2). Another 20 record dates don't exist in `draws`. `eu_euromillions_2024-10-11` lists a €200M win on a date where `draws` has a €29M jackpot and no winner.

```sql
SELECT count(*) AS differ, sum((d.w = 0)::int) AS draws_says_zero
FROM jackpot_records j JOIN (SELECT game_id, draw_date, max(jackpot_winners) AS w FROM draws
  WHERE jackpot_winners IS NOT NULL GROUP BY 1, 2) d USING (game_id, draw_date)
WHERE j.n_winning_tickets IS NOT NULL AND j.n_winning_tickets <> d.w;
-- 24, 21
```

**Fix:** Resolve each conflict against the operator's page, and add this comparison to the validator.

## 5. MINOR

| # | Problem | Evidence | Fix |
| --- | --- | --- | --- |
| m1 | Namibia disappears in pandas: `"NA"` is read as missing in 6 CSVs, including `countries.csv`. The database is correct | `pd.read_csv("data/curated/countries.csv").iso2.isna().sum()` → 1 | Document `keep_default_na=False`; recommend Parquet |
| m2 | Missing text is stored as `''`, never `NULL` (11.4M cells) | `SELECT count(*) FROM draws WHERE draw_number IS NULL` → 0 | Write `NULL`, or document the convention |
| m3 | 178 of 339 `ru_russian_lotto` draws are dropped, but `n_excluded_out_of_regime` says 0. Using all 339 gives p = 0.77, so nothing changes | `run_statistics.py:94-97`, `:120` | Count length mismatches as exclusions |
| m4 | 21 pairs of near-duplicate timeline events, some with conflicting dates (`1939_tr_…`: 1 June and 5 July). Nine staged events are silently dropped. One event is dated 2028 | `build_database.py:643-647` | Merge duplicates; mark planned events |
| m5 | 26 games are marked `active` with no draw in six months; `il_777` stops in 2013 | `games.status` against the last `draw_date` | Set status from data, or add `last_verified` |
| m6 | `main_numbers_drawn_order` is just the sorted list in 3,485 rows of four games (`lb_loto_libanais`, `jp_bingo_5`, `co_colorloto`, `ng_baba_ijebu_5_90`), and partly in others | Compare with `main_numbers` | Set to empty where the order is unknown |
| m7 | Values outside the documented lists: `games.draw_frequency` (151 rows), `operator_financials.source_type` (124), `games.draw_mechanism` (96), `games.jackpot_structure` (13) | Compare with `DATA_SCHEMA.md` | Extend the lists or map the values |
| m8 | "120 jurisdictions" hides thin coverage: 24 have 100 draws or fewer, 60 games have 31 or fewer, and 62% of rows are from the US | `SELECT iso2, count(*) FROM draws GROUP BY 1` | Publish a coverage table; state the US share |
| m9 | 17 scripts contain `/Users/alejandrotreny/…` paths | `git grep -l "/Users/alejandrotreny" -- pipeline` | Use `REPO_ROOT` |
| m10 | The Rack-5 z of +14.13 is called hypergeometric. The exact value is 14.58; the plain binomial gives 13.70 | 1,342 observed, 962 expected | Correct it in five documents and the dossier |
| m11 | Rebuilds match in content but not byte for byte: gzip timestamp, DuckDB file, last-digit rounding, one tie order | `cmp` on a rebuild | Set gzip `mtime=0`; round; break ties. Publish checksums of the shipped files |
| m12 | Leftover arithmetic errors: Italy Sisal 2023 and Missouri 2019 exceed 100% of sales; HKJC payout is 54% stored against 1.5% computed, because sales include racing and football; seven New York rows don't sum to 100 | `operator_financials`, `game_profitability_economics` | Correct at source |
| m13 | Two of the 35 "permanently unclaimed" tickets can still be claimed, by their own notes (`uncl_jp_au_2025_100m_active`, `uncl_jp_au_2024_4m_active`) | `unclaimed_prizes_and_payout_rules.notes` | Relabel |
| m14 | I inspected the 40 lowest p-values and the 40 highest reduced χ². Three come from a wrong pool definition, not from the draws. `ca_quebec_la_mini_r01` is tested as 0–9 in every position, but its first digit is never 0 in 686 draws (p = 0.008; the other five positions give 0.88). The others are `jm_svl_lotto_r01` and `py_mega_pozo_r01` (C5). No false-discovery result changes | `draw_statistics` ordered by `main_p_value` | Test positions 2–6 for La Mini, and check whether the source drops numbers starting with 0 |

## 6. VERIFIED PASS

| # | Check | Result |
| --- | --- | --- |
| P1 | Primary keys, 24 tables | Unique, no nulls |
| P2 | `draws` → games, regimes, countries, sources | 0 orphans; every draw inside its regime's dates |
| P3 | Main balls, 3,008,348 rows | None outside the declared range; sorted and drawn-order lists agree |
| P4 | Raw files against manifest | 1,812/1,812 hashes and sizes match (2.46 GB) |
| P5 | `source_url` columns | No `vertexaisearch` redirects, placeholders or blanks; no missing SHA-256 |
| P6 | Rebuild from staged data | All 27 tables identical in content |
| P7 | 87,974 draw IDs supplied by two or more agents | No conflict in numbers, bonus, ticket or winners |
| P8 | Hard-coded exclusions | Justified: `lv_keno_2014-06-15_2` copies an earlier session; `ba_loto_5` (214 rows) mixes two games |
| P9 | Joe (1993) correction | Simulated false-positive rate 4.6–5.2% at the 5% level (3.3% for n = 31); 0–1.3% without the correction |
| P10 | False-discovery control | q-values reproduce. The same 13 regimes reject after removing duplicates and splitting regimes (746 tests) |
| P11 | Special cases in `run_statistics.py` | `jp_bingo_5` (df = 32), `ca_western_extra`, `ca_atlantic_tag`, `us_2by2`, Lightning Lotto and the Spanish Reintegro are handled correctly |
| P12 | Nine anomaly statistics | All headline χ² values reproduce |
| P13 | Independent sources | Six of nine confirmed (M11) |
| P14 | `state_fiscal_capture` | Components add up; the US row equals the 45 states, with no double count when filtered by level |
| P15 | Unclaimed prizes | US states are not counted twice: $2.04B + $1.08B = $3.12B |
| P16 | Published Study 3, 4 and macro coefficients | Reproduce. The trimmed 2009 coefficient holds at cutoffs of 40%, 60% and 100%, when any large country is left out, with fiscal-year alignment, and under a wild-cluster bootstrap (p = 0.004). It does not hold untrimmed (M8) |
| P17 | El Gordo and Milan claims | 215 draws, two exact repeats; Milan 1995–99 p = 0.84 |
| P18 | README row counts and relative links | All 24 counts match; no broken links in the README, schema or reports |
| P19 | Text copied from Wikipedia | No substantial copying: matches with 213 archived pages are short and mostly organisation names |
| P20 | Media | No image files in the repository; all 343 rows have an author and a licence |

## 7. Numbers to correct in the documents

Report names are shortened where the meaning is clear.

| Location | Says | Live value |
| --- | --- | --- |
| `README.md:7`, `:51` | 0 foreign-key violations, all tables | 54 orphans (M1) |
| `README.md:7`, `:36` | Raw **primary** archives | About 69% of draws come from third-party aggregators |
| `README.md:13` | 306,217 **verified** winner counts | 13,039 are wrong (C2) |
| `README.md:16` | Gross and net bases "cleanly separated" | Mixed in `v_country_economics` (M2) |
| `README.md:19` | Timeline to 2026 | To 2028 |
| `README.md:23` | 26 online shares | 27 |
| `README.md:37` | 296 peer-reviewed papers and monographs | 249 journal articles, 38 preprints, 9 other |
| `README.md:45` | 2.0× profit "on equal sales" | 1.9×, on 6% lower sales |
| `README.md:48` | "6 spheres incl. Africa" | Africa is South Africa; Asia is Israel |
| `DATA_SCHEMA.md:242` | 80+ jurisdictions | 126 |
| `DATA_SCHEMA.md:252`, `:274` | "20" and "24" tables, numbered 1–25 | 24 source tables. Table 9 (`draw_statistics`) is derived, which is why numbering reaches 25; say so |
| `DATA_SCHEMA.md:255` | 52 nations | 82 |
| `DATA_SCHEMA.md:258` | 28 countries, 43 operators | 42, 68 |
| `DATA_SCHEMA.md:261` | 152 games, 66 jurisdictions | 262, 78 |
| `DATA_SCHEMA.md:264` | 67 countries | 78 |
| `DATA_SCHEMA.md:267` | 61 games, 50 jurisdictions | 99, 78 |
| `DATA_SCHEMA.md:280` | 35 unclaimed tickets, 17 countries | 14 countries |
| `STATISTICAL…:39` | 0 bonus rejections | 1 |
| `STATISTICAL…:76` | Four additional anomalies | Eight beyond `cn_dlt` |
| `STATISTICAL…:83` | q between 0.013 and 0.017 | 0.0176–0.0222 |
| `STATISTICAL…:85`, `:102` | Italy 1939–2026, 77,704 draws | The table beneath covers 1871–2026, 105,915 draws |
| `WAVE3_STATE…:3` | 20 canonical tables | 24 |
| `WAVE3_STATE…:109-110` | See M9 | See M9 |
| `WAVE3_STATE…:244` | 314× affordability gap | Latest prices only; based on GDP per hour worked, not wages |
| `WAVE3_ANOMALY…:186` | 290 regimes; 0/15 digital rejections | 417 regimes; 1 of 49 (Ontario) |
| `WAVE4_GRAND…:198-200` | Hardware covers all draw jurisdictions | 78 of 120; 42 have none |
| `WAVE4_GRAND…:201` | 8 of 9 anomalies on physical machines | 7 of 9 at most |
| `WAVE4_NEW…:101-102` | Control digit counts | See M12 |
| `NOVEL…:67` | 455 regimes | 604 |
| `NOVEL…:173` | Sales share "completely income-invariant" | Not significant (p = 0.78), which doesn't show invariance |
| `FRONTIER…:24`, `:76`, `:173`, `:189`, `:203` | 612,146 draws, 166 games, 47 jurisdictions | 3,008,348, 573, 120 |
| `famous_cases_dossier`, `case_2024_intl_planetary_437_…` | 430/437 regimes and 83/83 bonus drums pass | 738/751 and 115/116 |

## 8. What can go in the deposit

| Material | Status | Where it goes |
| --- | --- | --- |
| Country, operator, tax, financial and macro tables | Facts you compiled | **Core**, CC BY 4.0; credit the World Bank and ECB |
| Draws from official operators and state open data | Lower risk; I didn't read each operator's terms | **Core**, once the terms are recorded |
| Draws from Hugging Face (189,020) | Labelled CC BY 4.0 | **Core**; credit each dataset |
| Draws from LotteryCorner (1,432,073) | Republishing forbidden | **Hold out.** Source URL and collector only |
| Draws from Magayo (1,357) | Personal, non-commercial use only | **Hold out** |
| Draws from LotteryExtreme (226,716), Lottolyzer (22,175), LotteryGuru (14,231) and other mirrors such as mbnet.com.pl, 17500.cn, silop.it and pilio.idv.tw (about 196,000) | Terms not recorded | **Hold out** until checked |
| Timeline, civic, traditions and dossier text | Your wording, researched largely from Wikipedia | **Core**, after C3; cite the articles |
| `archival_media_manifest` | Metadata only | **Core**; never bundle the images |
| Saved Wikipedia pages in `data/raw/` | CC BY-SA | **Pointer only**, or a separate CC BY-SA file |
| Annual reports, PDFs, web pages in `data/raw/` | Third-party copyright | **Pointer only**: URL, SHA-256, access date |
| `abstract_snippet` in the literature CSVs | Publishers' abstracts (207 of 296 rows in the main file) | **Remove** the column; keep the DOIs |
| Code | Yours | MIT, with a `LICENSE` file |

## 9. Release checklist

1. [ ] Correct the Dominican case and relabel the other five (C3).
2. [ ] Get an answer on LotteryCorner, Magayo and the sites with unrecorded terms; split the deposit accordingly (C4, M16).
3. [ ] Remove the 6,089 false draws (C1).
4. [ ] Repair `jackpot_winners`; add a status column (C2, M23).
5. [ ] Split the 15 regimes; set invented dates to `NULL` (C5).
6. [ ] Mark shared draws; fix the mislabelled fields (M14, M15).
7. [ ] Repair the country view and scope labels (M2, M3).
8. [ ] Rebuild, then rerun every study with the corrections in M4–M8.
9. [ ] Replace typed-in numbers with computed ones; disclose all rejections (M9, M10).
10. [ ] Archive the missing evidence, downgrade three anomalies to single-source, fix the DOI and the control tables (M11–M13).
11. [ ] Register the 188 raw files; replace homepage links (M17, M18).
12. [ ] Make `validate.py` check everything above and fail loudly; protect the build from empty input (M1, M19).
13. [ ] Add `LICENSE`, `CODEBOOK.md`, checksums and pinned requirements; set the version (M20).
14. [ ] Correct the documents (section 7) and remove private winners' names (M22).
15. [ ] Test the final package from an empty folder on another machine.
16. [ ] Obtain the owner's explicit approval before publishing (Golden Rule 5).

## 10. Limits of this audit

- I checked draws against second sources only for the anomaly windows and the defects above. Most games rest on one source.
- C1, C2 and C5 list what my detectors found. Smaller defects of the same kind may remain, especially in games with few draws.
- Court outcomes in C3 come from press reports, not court records. I fact-checked the cases that looked doubtful, not all 100 dossiers.
- I tested 1,265 of 2,129 distinct URLs, for availability only, not whether the page supports the figure.
- The Wikipedia comparison looks for eight-word matches with archived pages. It wouldn't catch close paraphrase or translation.
- Licensing comments are not legal advice.
