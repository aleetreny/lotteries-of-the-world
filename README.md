# Lottery Atlas — Global National Lotteries Database

**World National Lotteries: History, Traditions, State Fiscal Capture, Game Profitability, Hardware Forensics & Historical Draw Distributions.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Project status:** **Wave 1 + Wave 2 + Wave 3 complete** — **22 specialist acquisition & forensic agents** completed with **0 foreign-key violations**, **0 unassigned regimes**, and **1,061/1,061 raw primary archives (`827.3 MB`) verified by SHA-256**. Ready for Zenodo Core packaging and Phase 2 static editorial web atlas (inspired by [*Flags, Year by Year*](https://aleetreny.github.io/Computational-Vexillology/)).

## Unified Database Snapshot (`data/db/lottery_atlas.duckdb` — 92.3 MB, 20 Canonical Tables + Statistical Views)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **2,146,357** | **385** games across **78** jurisdictions (`1812-12-18` to `2026-12-22`, **215 years**); **238,066** draws with verified `jackpot_winners` (`25` jurisdictions); **100%** regime-matched |
| `countries` | **224** | Sovereign states & key territories (World Bank GDP/pop, 99.6% FX, legal status, **95.1% tax-regime resolution** [only 4 unknown], **100%** monopoly & cultural coverage) |
| `operators` | **257** | WLA (159), European Lotteries (67), CIBELAE, ALA, 45 US states, Italy lottery-only operators, China, Japan, Australia, Canada, etc. |
| `operator_financials` | **843** | Multi-year audited sales, prizes paid, good causes & RTP across **61 economies** (`GROSS_SALES` vs. `GGR_REVENUE` cleanly separated) |
| `games` | **404** | Active & iconic historical national/subnational lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **609** | Exact historical ball-matrix and ticket-pool windows with `math.comb` combinatorics |
| `historical_timeline` | **391** | Verified global milestones (`205 BCE` Han Dynasty to `2026`) across 77 jurisdictions & 9 categories |
| `state_fiscal_capture` | **97** | **"Double-Dip / Triple-Dip" State Fiscal Capture Audit**: **52 sovereign nations** (`$103.17B/yr`) + **all 45 US lottery states** (`$29.66B/yr` = `2.01%` of US state tax revenue), decomposed into direct transfers + operator tax + winner tax clawback & `% of gov tax revenue` |
| `game_profitability_economics` | **162** | Game-by-game & product-category profitability across **28 countries & 43 operators** (`draw_lotto` vs. `instant_scratch` vs. `daily_digits` vs. `passive_raffle` vs. `keno` vs. `sports_betting`) |
| `draw_hardware_and_rng` | **152** | Global draw hardware, ball physics, manufacturer (`Smartplay`, `Akanis/WinTV`, `Ryo Catteau`, `SELAE`, `Szrek2Solutions`, UK `ERNIE 5` QRNG), and RNG migration census across **66 jurisdictions** |
| `participation_and_demographics` | **67** | Adult participation surveys (`22`), online/digital sales share (`25`: `0%` China to `81%` Norway), Quick-Pick splits, POS density per 100k adults (`42`), and **8 peer-reviewed Suits Regressivity Indices** (all strictly negative) |
| `ticket_price_history` | **242** | Nominal, CPI-adjusted real 2025-USD, and **wage-minutes affordability** milestones across **61 flagship games & 50 jurisdictions (`1812–2026`)** — revealing a **314× global spread** |
| `famous_cases_dossier` | **76** | Curated living-museum dossiers of scandals, syndicates, physical anomalies & **15 economic natural experiments** across **27 jurisdictions** (**70/76 = 92.1% DOI-verified** across 81 unique DOIs) |
| `prize_tiers` | **483** | Complete statutory prize-tier payout tables across **65 flagship lotteries** (`60` complete for exact **Lottery Gini**) |
| `jackpot_records` | **192** | Verified global top & national-record jackpots across **63 countries** & **94 games** (advertised vs. cash vs. post-tax net USD) |
| `civic_projects_funded` | **100** | Geolocated civic monuments, museums, universities, hospitals & Olympic venues built by lotteries (`1441–2025`, 57 countries) |
| `cultural_traditions_catalog` | **124** | Structured rituals, annual super-draws, dream-book numerology & superstitions across **82 jurisdictions** |
| `archival_media_manifest` | **201** | Live-harvested **Wikimedia Commons** open-license images (`1593–2026`, incl. draw machines, tickets, historic prints & civic landmarks) |
| `macro_indicators_ppp` | **217** | World Bank PPP GDP/capita, PPP conversion factors, **168** income Gini coefficients, adult & urban demographics |
| `sources_manifest` | **1,061** | Verbatim raw primary source archives (**827.3 MB** local under `data/raw/`, **1,061/1,061** SHA-256 verified) |
| `ACADEMIC_LITERATURE_W2_EXPANSION` | **296** | API-verified peer-reviewed papers & monographs (`1960–2026`, incl. **99** new `2020–2026` works; OpenAlex + Crossref + arXiv + Zenodo) |

## Research Reports & World-First Empirical Outputs

| Path | Contents |
| --- | --- |
| [`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) | **Wave-3 Epic Synthesis**: State fiscal capture rankings & Double/Triple-Dip (`$103.2B` sovereign + `$29.7B` US states), Game Profitability Paradox (`draw_lotto` 2.0× profit over scratch-offs on equal turnover), **Hardware vs. Uniformity** (Pneumatic Air-Mix `17.04%` vs. Gravity `8.33%` $p=0.041$ & vs. Certified Digital RNG `0.00%` $p=0.023$), Digital/Suits/314× Affordability divides, and 76-case Museum Index |
| [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) | Independent dual-source forensic audit confirming all four Wave-2 anomalies (`lt_jega` 4-column stratification $r=-0.840$, `lv_keno` 10-ball block depletion on `latloto.lv`, `ci_loto_bonheur` Digital vs. 3 clean controls, `au_super_66` 6-barrel batch bias verified via NLA Trove) |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | 4-discipline literature frontier map (`296` papers), live Zenodo/Kaggle/Web competitive audit (crediting Mingjie Zhang 2026 on `cn_dlt`), and adversarial kill-test of 7 flagship questions |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](research/NOVEL_EMPIRICAL_STUDIES.md) | **Five world-first empirical results**: Global Lottery Gini (`60` flagships), 70-Year Jackpot Fatigue Arms Race (`103` multi-regime games), Cross-Cultural Conscious Selection Tax (`40,474` winning draws across 5 spheres incl. Germany 1955–2021), Double Regressivity (`r = -0.653, p = 0.0018`), and Global Jackpot Tax/Annuity Illusion (`192` records) |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | Planetary regime-segmented uniformity census (`560` regimes across `378` games, Joe 1993 correction + BH-FDR, 13 BH-FDR rejections incl. newly discovered Ontario Daily Keno `2020–2024` & Official German Spiel 77 `1999–2006`), El Gordo `1812–2026`, and Italy 11-wheel Lotto `1871–2026` |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Five institutional diffusion waves (`205 BCE – 2025`), 4 mechanic archetypes, and 4-class forensic scandal typology |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated FK/PK integrity report (`0` orphans across all 20 tables), `1,061/1,061` SHA-256 checksum audit (`827.3 MB`), and Zenodo licensing tier breakdown |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md) | Canonical 20-table (+ derived stats) relational data contract & Zenodo codebook blueprint |

## Reproduce Locally

```sh
source .venv/bin/activate
PYTHONPATH=. python pipeline/transform/build_database.py
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py
PYTHONPATH=. python pipeline/validate.py
```

## Licence & Attribution

- Original compilation, harmonization scripts, documentation, and statistical code: **MIT** (code) and **CC BY 4.0** (curated metadata, historical synthesis, and derived statistics).
- Raw historical draw results are uncopyrightable public historical facts; third-party source URLs, SHA-256 hashes, and license tiers (`open_public_domain`, `open_cc`, `public_facts_only`) are tracked per record in `data/curated/sources_manifest.csv` prior to Zenodo release.
