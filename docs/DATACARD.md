# Lottery Atlas v1.0.0 — Dataset Card & Limitations (`local_full`)

## 1. Overview & Provenance

- **Creator:** Alejandro Treny Ortega (University College London, ORCID `0009-0006-5270-0481`).
- **Version & Release Date:** `1.0.0` (`2026-12-22`).
- **Licenses:** Curated dataset tables & documentation under **CC BY 4.0**; pipeline & analytical code under **MIT** (see `LICENSE` and `docs/THIRD_PARTY_NOTICES.md`).
- **Build Mode:** `local_full` (`3,049,141` draw rows [`3,033,356` primary non-duplicate draws] across `573` games and `120` jurisdictions, `1812-12-18` to `2026-12-22`; `343,903` draws with non-null `jackpot_winners` across `44` jurisdictions).

## 2. Geographic Coverage & Sampling Skew

Users should account for strong geographic concentration in the historical draw archive:
- **United States Share:** US federal/multi-state and state lotteries account for **`1,906,462` draws (`62.5%` of total rows)** because daily multi-session Pick 3 / Pick 4 / Keno games generate 365–1,095 draws/year and US states publish long open-data archives.
- **Thin-Coverage Jurisdictions & Games:** `24` of `120` draw jurisdictions have `<= 100` draws in this build, and `60` of `573` games have `<= 31` draws. Cross-country statistical summaries should weight or stratify by game/regime rather than pooling raw draw counts.
- **Single-Source vs. Dual-Source Draw Verification:** Routine historical draw series generally rest on a single official or open-license feed; independent full-window second-source verification has been executed specifically for major statistical anomalies (`cn_dlt` vs archived `500.com`, `lt_jega` vs `loterijos.net`, `de_spiel_77` vs `dielottozahlende.net`, `ca_quebec_banco` vs Loto-Québec, `ua_keno` vs `lotorezultaty.com.ua`, `ca_ontario_daily_keno` vs `ca.lottonumbers.com`). `au_super_66` (official Lotterywest CSV), `ci_loto_bonheur_5_90` (official LONACI API), and `lv_keno` (mirror archive) remain single-source.

### Top 25 Jurisdictions by Draw Volume in This Build

| iso2   |   n_draws |   n_games |   pct_of_draws | first_draw   | last_draw   |
|:-------|----------:|----------:|---------------:|:-------------|:------------|
| US     |   1906462 |       183 |          62.52 | 1975-05-22   | 2026-12-22  |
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

1. **Rule-Regime Segmentation:** All uniformity tests (`draw_statistics`) segment strictly by `(game_id, regime_id)` and exclude non-primary shared draws (`is_primary_record = FALSE`). Multiple regimes within the same game are not statistically independent across hardware comparisons.
2. **Macroeconomics & Regressivity:** Country-level correlations (`v_country_economics`) are ecological comparisons across nations (not household-level microdata). Effective post-tax RTP in `v_country_economics` applies top statutory prize-tax rates as an upper-bound scenario (ignoring exemptions/thresholds).
3. **Post-Event Digital Covariate in COVID-19 Comparison:** `online_digital_sales_share_pct` was surveyed primarily in `2022–2024` (post-pandemic); 2020 sales comparisons by digital share are retrospective descriptions and cannot establish causal pre-lockdown resilience.
4. **Unclaimed Prizes:** National aggregates combine heterogeneous fiscal years (including the 2013–2017 US audit benchmark); totals represent a mixed-vintage scenario estimate rather than a single-calendar-year global sum.
5. **Source-URL Granularity:** Some governance, price, and hardware rows link to operator regulatory homepages or annual-report portals where deep-link URLs are unstable; raw retrieved files are indexed with SHA-256 digests in `sources_manifest.csv`.

## 4. Ethics, Privacy & Legal Compliance

- **GDPR / Personal Data Minimization:** All private individual lottery winners' names and ages have been anonymized across `jackpot_records` and `famous_cases_dossier`. Only public institutional officials or documented court-proceeding defendants appear where legally relevant.
- **Court-Outcome Accuracy:** Criminal/scandal classifications in `famous_cases_dossier` distinguish proven criminal convictions (`proven_criminal_rigging`) from acquittals, prescribed cases without verdict (`alleged_rigging_no_conviction`), governance corruption, and broadcast errors.
- **Third-Party Rights & Exclusions:** All restricted commercial mirrors (e.g. LotteryCorner, Magayo, Lottolyzer, LotteryGuru, Take That Ltd sites), unverified mirrors, CC BY-SA draw tables, ODbL country dumps (`mledoze/countries`), non-redistributable FX feeds (`ExchangeRate-API`), copyrighted publisher abstracts (`abstract_snippet`), and raw third-party PDFs/images are excluded from the CC BY 4.0 Zenodo Core package (see `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`).
