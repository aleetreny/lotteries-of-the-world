# Lottery Atlas v1.0.0 — Dataset Card & Limitations (`local_full`)

## 1. Overview & Provenance

- **Creator:** Alejandro Treny Ortega (University College London, ORCID `0009-0006-5270-0481`).
- **Version & Release Date:** `1.0.0` (`2026-12-22`).
- **Licenses:** Curated dataset tables & documentation under **CC BY 4.0**; pipeline & analytical code under **MIT** (see `LICENSE` and `docs/THIRD_PARTY_NOTICES.md`).
- **Build Mode:** `local_full` (`3,049,139` draw rows [`3,033,346` primary non-duplicate draws] across `573` games and `120` jurisdictions, `1812-12-18` to `2026-12-22`; `343,909` draws with non-null `jackpot_winners` across `44` jurisdictions).

## 2. Geographic Coverage & Sampling Skew

Users should account for strong geographic concentration in the historical draw archive:
- **United States Share:** US federal/multi-state and state lotteries account for **`1,906,460` draws (`62.5%` of total rows)** because daily multi-session Pick 3 / Pick 4 / Keno games generate 365–1,095 draws/year and US states publish long open-data archives.
- **Thin-Coverage Jurisdictions & Games:** `24` of `120` draw jurisdictions have `<= 100` draws in this build, and `60` of `573` games have `<= 31` draws. Cross-country statistical summaries should weight or stratify by game/regime rather than pooling raw draw counts.
- **Single-Source vs. Dual-Source Draw Verification:** Routine historical draw series generally rest on a single official or open-license feed; independent second-source checks have been executed for major statistical anomalies (`ca_ontario_daily_keno` vs `ca.lottonumbers.com` [7,964/7,966], plus a **partial sampled-window** check of `ca_quebec_banco` vs official Loto-Québec [`2,923 / 7,305` draws across 8 sampled years inside `1994–2013` (`1994, 1995, 2000, 2005, 2008, 2010, 2012, 2013`) plus `730` post-window draws in `2015` and `2018` = `3,653 / 3,653` exact matches — partial-window check, not full-window coverage]). Additional forensic dossiers in `research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md` and `research/WAVE4_NEW_ANOMALIES_FORENSICS.md` covering held-out local-only draw series (`de_spiel_77` vs `dielottozahlende.net` [1,278/1,278], `cn_dlt` vs archived `500.com` [962/962], `lt_jega` vs `loterijos.net`, `ua_keno` vs `lotorezultaty.com.ua` [9,385/9,386], and single-source `au_super_66`, `ci_loto_bonheur_5_90`, and `lv_keno`) require the local research archive (`local_full`) for direct row-level reproduction.

### Top 25 Jurisdictions by Draw Volume in This Build

| iso2   |   n_draws |   n_games |   pct_of_draws | first_draw   | last_draw   |
|:-------|----------:|----------:|---------------:|:-------------|:------------|
| US     |   1906460 |       183 |          62.52 | 1975-05-22   | 2026-12-22  |
| CA     |    169652 |        39 |           5.56 | 1982-06-12   | 2026-12-19  |
| IT     |    116891 |         4 |           3.83 | 1871-01-07   | 2026-12-21  |
| MX     |     61119 |        12 |           2    | 1984-08-19   | 2026-12-20  |
| PL     |     50682 |         7 |           1.66 | 1957-01-27   | 2026-12-22  |
| CN     |     39609 |         8 |           1.3  | 2002-01-01   | 2026-12-22  |
| BR     |     34567 |        10 |           1.13 | 1962-09-15   | 2026-12-21  |
| FI     |     29866 |         4 |           0.98 | 1971-01-10   | 2026-12-22  |
| FR     |     27784 |         4 |           0.91 | 1976-05-19   | 2026-12-21  |
| LV     |     27685 |         3 |           0.91 | 2000-01-08   | 2026-12-06  |
| ES     |     27471 |         7 |           0.9  | 1812-12-18   | 2026-12-22  |
| DE     |     27366 |         5 |           0.9  | 1955-10-09   | 2026-12-21  |
| NZ     |     25805 |         3 |           0.85 | 1987-08-01   | 2026-12-22  |
| TW     |     25428 |         6 |           0.83 | 2003-04-07   | 2026-12-22  |
| AU     |     24214 |         7 |           0.79 | 1986-11-08   | 2026-12-22  |
| SK     |     23902 |         4 |           0.78 | 1957-04-28   | 2026-12-21  |
| PH     |     23613 |         9 |           0.77 | 2008-01-02   | 2026-12-21  |
| UA     |     23550 |         4 |           0.77 | 2001-04-11   | 2026-12-21  |
| GR     |     23190 |         4 |           0.76 | 2000-01-01   | 2026-12-22  |
| LT     |     23018 |         2 |           0.75 | 1996-09-25   | 2026-12-21  |
| BE     |     22381 |         3 |           0.73 | 1978-02-04   | 2026-12-21  |
| HU     |     20616 |         5 |           0.68 | 1957-03-09   | 2026-12-21  |
| IE     |     20547 |         3 |           0.67 | 1988-04-16   | 2026-12-21  |
| JP     |     19179 |         7 |           0.63 | 1980-12-31   | 2026-12-22  |
| PR     |     17041 |         6 |           0.56 | 2018-06-15   | 2026-12-21  |

## 3. Methodological Scope & Analytical Caveats

1. **Rule-Regime Segmentation:** All uniformity tests (`draw_statistics`, including passive-raffle ending digits `terminaciones`) segment strictly by `(game_id, regime_id)` and exclude non-primary shared draws (`is_primary_record = FALSE`). Multiple regimes within the same game are not statistically independent across hardware comparisons. Malta (`mt_super_5_plus`) and Paraguay (`py_mega_*`) split dates are empirically localized pending official operator bulletins; small-expected-cell tests (`min_expected_cell_count < 5`) are flagged via `chi2_asymptotic_valid = FALSE`.
2. **Macroeconomics & Regressivity:** Country-level correlations (`v_country_economics`) are ecological comparisons across nations (not household-level microdata). Effective post-tax RTP in `v_country_economics` applies top statutory prize-tax rates as an upper-bound scenario (ignoring exemptions/thresholds).
3. **Post-Event Digital Covariate in COVID-19 Comparison:** `online_digital_sales_share_pct` was surveyed primarily in `2022–2024` (post-pandemic); 2020 sales comparisons by digital share are retrospective descriptions and cannot establish causal pre-lockdown resilience.
4. **Unclaimed Prizes:** National aggregates combine heterogeneous fiscal years (including the 2013–2017 US audit benchmark); totals represent a mixed-vintage scenario estimate (`$3.12B` combining `uncl_agg_us_national` + non-US rows, strictly excluding US state sub-rows) rather than a single-calendar-year global sum.
5. **Source-URL Granularity & Provenance Index:** Some governance, price, and hardware rows link to operator regulatory homepages where deep-link URLs are unstable (we do **not** auto-substitute unrelated deep URLs from the same host). `data/curated/provenance_granularity_index.csv` catalogs every `(table_name, host)` reference count, homepage-only count, whether a local archived file exists in `sources_manifest.csv` (`has_local_archived_manifest_file`), and sample archived `source_id`s + SHA-256 digests where local raw snapshots exist (external web references without local raw files have `n_archived_manifest_files = 0`).
6. **Calendar, Field-Level Coalescing & Winner-Reporting Caveats:** Any draw field coalesced from a second Core-eligible feed is explicitly attributed in `draws.supplemental_source_ids` (JSON `field -> donor_source_id`). Selective positive-only winner-reporting eras (`us_nj_pick_6 < 2015-03-09`, `pl_lotto < 2014-02-01`) are explicitly flagged via `jackpot_winners_status = 'reported_positive_only_era'` and excluded from Study 3. In `local_full`, Ghana NLA weekday offsets and 8 unresolved duplicate-draw-number pairs are tagged in `extra_label` and isolated via `is_primary_record = FALSE`.

## 4. Ethics, Privacy & Legal Compliance

- **GDPR / Personal Data Minimization:** Private individual lottery winners, claimants, syndicate members, and minors have been minimized and anonymized across `jackpot_records`, `famous_cases_dossier`, `historical_timeline`, `unclaimed_prizes_and_payout_rules`, and `cultural_traditions_catalog` (including the anonymized 4-time Texas statistical-coincidence case, the 2004 Xi'an BMW instant-lottery ticket-holder, the 2024 China SSQ record holder, the 2016 Belgian record winner, the 2015 California unclaimed-ticket claimant, the 1955 German inaugural draw child participant, and the 2005–2012 Massachusetts Cash WinFall private syndicate players), enforced by hash-only and standalone age-pattern guards in `pipeline/validate.py` across all five narrative tables. Public historical figures (e.g., Voltaire), public broadcast hosts (e.g., ARD TV hosts), institutional officials, or documented criminal defendants appear only where historically or legally relevant.
- **Court-Outcome Accuracy:** Criminal/scandal classifications in `famous_cases_dossier` distinguish proven criminal convictions (`proven_criminal_rigging`) from acquittals, prescribed cases without verdict (`alleged_rigging_no_conviction`), governance corruption, and broadcast errors.
- **Third-Party Rights, Core Inclusion Policy & License Scope:** Every draw-bearing `source_id` in Zenodo Core has an explicit `CORE_ELIGIBLE_OPEN_LICENSE` or `CORE_ELIGIBLE_OFFICIAL` entry with dated `checked_urls` (`2026-12-24`) in `draw_host_rights_audit.json`, enforced **prior to draw coalescing** so zero cells leak from excluded donors (and every coalesced field is logged in `draws.supplemental_source_ids` and `data/curated/supplemental_donor_evidence.csv`). Our inclusion rule excludes all commercial/fan mirrors without open-data licenses, **all 35 GitHub draw repositories** (`26` no-SPDX + `1` GPL + `1` doc-only CC BY LottoLens PH citing unofficial `lottopcso.com` + `6` code-only MIT/ISC + `1` MIT explicitly excluding data), **7,222** third-party mirror rows inside HuggingFace Canada (`76` Western Pick/Extra citing `LotteryExtreme`/`LotteryGuru` + `4,607` `ca_ontario_megadice` + `1,692` `ca_ontario_49` + `847` `ca_lottario` citing `lottonumbers`), **all 37 US & international official agency hosts** whose checked legal pages carry explicit copying, scraping, non-commercial, or prior-written-consent clauses (`OH, MI, FL, SD, NC, CO, CT, ID, NJ, MUSL, WA, DC, LA, VA, TX, MA, GA, RI, MS`, `ONCE, Singapore Pools, Swisslos, Mexico gob.mx, FDJ, LONACI, Lotto Bayern, Ghana NLA, Slovenia Loterija, LONATO, LONASE, Lotterywest, Österreichische Lotterien/win2day, Baloto, WestLotto, Lotto Jordan, Brightstar Lottery Italy, Puerto Rico Hacienda`), CC BY-SA 4.0 draw portals (`datos.gov.co`, `es.wikipedia.org`), `mledoze/countries` (ODbL 1.0 — replaced independently via UN M49 + World Bank CC BY 4.0 + `iso4217_list_one.xml`), `ExchangeRate-API` FX rates, copyrighted publisher abstracts (`abstract_snippet`), and raw third-party PDFs/images. The **21 active Core draw hosts** comprise **3 explicit open-license/open-data hosts** (12 pinned CC BY 4.0 Hugging Face datasets with §3(a) credits, Open NY `data.ny.gov`, CC0 1.0 `mbnet.com.pl`) plus **18 official lottery agencies** distributed strictly as uncopyrightable historical winning-number facts (`public_facts_only`) where no explicit prohibition on historical winning-number facts was located on checked public pages; silence of a notice, general copyright footers, HTTP 403 secondary pages, or unresolved API-specific terms are explicitly documented per host rather than claimed to be affirmative redistribution grants (see `docs/THIRD_PARTY_NOTICES.md` and `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`). Our **CC BY 4.0** license covers our original compilation, schema, staged/curated tables, audit metadata, and documentation without sublicensing third-party terms.
