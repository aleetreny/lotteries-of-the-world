# Lottery Atlas — Global National Lotteries Database (v1.0.0)

**World National Lotteries: History, Traditions, State Fiscal Capture, Game Profitability, Macro-Shock Resilience, Governance, Unclaimed Prizes, Charity Ecosystems, Draw Hardware Forensics & Historical Draw Archives.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25602276.svg)](https://doi.org/10.5281/zenodo.25602276) [![License: CC BY 4.0](https://img.shields.io/badge/Data%20License-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/) [![License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](../LICENSE)

> **Release Status (Local Full Research Build v1.0.0 (Full Archive + Zenodo Core Packaging Ready)):** **0 foreign-key violations across all 42 audited FK edges** spanning **24 canonical tables**, **0 unassigned regimes**, **0 out-of-range main or bonus balls**, **0 known phantom draws passing automated calendar guards**, **0 placeholder-zero winner windows**, **0 SHA-256 tier conflicts**, and **fail-loud automated validation (`pipeline/validate.py`, exit code 0)**. Original compilation, schema, curated tables & documentation are released under **CC BY 4.0**; pipeline & analytical code under **MIT** (see [`LICENSE`](../LICENSE), [`docs/THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), and [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](EXCLUSIONS_AND_LICENSE_AUDIT.md)).

## Database Snapshot (`data/db/lottery_atlas.duckdb` — 129.8 MB, 24 Canonical Tables + 3 Derived Statistical Tables + 5 SQL Views)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **3,132,849** | **3,117,073** primary non-duplicate draws across **573** games and **120** jurisdictions (`1812-12-18` to `2026-12-24`); **355,165** draws with audited `jackpot_winners` across **44** jurisdictions (`jackpot_winners_status` separates complete rollover eras from positive-only historical eras; `is_primary_record` & session-unique `shared_draw_group_id` link shared draws) |
| `countries` | **225** | **223** sovereign states/territories + `INTL` supranational + `JG` World Bank Channel Islands aggregate (`UN M49` + `World Bank CC BY 4.0` EN/ES taxonomy + `ISO 4217` + `US Treasury PD` FX; Namibia `iso2="NA"` — always use `keep_default_na=False` in pandas!) |
| `operators` | **276** | National, subnational flagship, US state, and supranational lottery operators (incl. `gb_nsandi` benchmark) |
| `operator_financials` | **1,146** | Multi-year audited sales, prizes paid, good causes & RTP across **64** economies (`GROSS_SALES`, `GGR_REVENUE`, and `SURPLUS_ONLY` strictly separated) |
| `games` | **583** | Active & historical national/subnational lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **819** | Historical ball-matrix and ticket-pool windows with audited splits (unknown start dates stored as empty/NULL rather than invented) |
| `historical_timeline` | **460** | Global milestones (`-205` to `2028`, with `event_status` separating historical records from scheduled 2028 policy commitments) across **113** jurisdictions |
| `state_fiscal_capture` | **127** | Decomposed state fiscal capture (**82** sovereign nations/territories + **45** US states; never add sovereign US and 45 state rows together; `capture_identity_status` documents decomposed vs independent totals) |
| `game_profitability_economics` | **225** | Game & product-category profitability across **42** countries and **68** operators (`is_nested_subcomponent` flagged to prevent double counting) |
| `draw_hardware_and_rng` | **262** | Global draw hardware, ball physics, manufacturer, and RNG migrations across **78** jurisdictions |
| `participation_and_demographics` | **78** | Adult participation surveys, **27** online/digital sales shares, 9 Quick-Pick shares, retail POS density, and 8 published national Suits Regressivity Indices |
| `ticket_price_history` | **336** | Nominal, real 2025-USD, and GDP-per-hour-worked affordability milestones across **99** games and **78** jurisdictions (`1812–2026`) |
| `famous_cases_dossier` | **100** | Curated living museum of scandals, syndicate exploits, statistical anomalies & economic natural experiments (criminal outcomes verified & private individual winners anonymized) |
| `lottery_regulation_and_governance` | **152** | **106** sovereign/territories + **46** US lottery jurisdictions: legal age, winner anonymity, claim deadlines, online legality & WLA RGF levels |
| `unclaimed_prizes_and_payout_rules` | **72** | **37** annual unclaimed prize records + **33** permanently expired tickets + **2** still-active unclaimed tickets (**22** jurisdiction codes total; **14** among individual tickets) |
| `macro_shock_longitudinal_panel` | **594** | 54-year annual panel (`1973–2026`, **44** economies) paired with World Bank real GDP growth, unemployment & CPI |
| `charity_and_postcode_lotteries` | **40** | Audited charity, postcode, class & prize-linked savings lotteries across **14** codes (`INTL` consolidated Novamedia row separated from national rows) |
| `prize_tiers` | **707** | Statutory prize-tier payout tables across **107** games (92 eligible single-ticket games: 77 exact statutory tables + 1 deterministic enumeration + 14 partial-rescaled) |
| `jackpot_records` | **192** | Historic & national-record jackpots across **63** countries (private winners anonymized; `draw_reconciliation_status` tracks reconciliation against `draws`) |
| `civic_projects_funded` | **193** | Geolocated civic monuments, museums, universities, hospitals & Olympic venues funded by lotteries (`1441–2025`, **97** jurisdictions) |
| `cultural_traditions_catalog` | **190** | Structured national rituals, super-draws, dream-book numerology & superstitions across **126** jurisdictions |
| `archival_media_manifest` | **343** | Wikimedia Commons open-license **metadata pointers only** (`1558–2026`, **89** jurisdictions; zero image bytes bundled) |
| `macro_indicators_ppp` | **217** | World Bank PPP GDP/capita, PPP conversion factors, income Gini coefficients, adult & urban demographics |
| `sources_manifest` | **2,385** | Provenance, SHA-256 checksum & license registry (raw third-party files are pointer-only in Zenodo Core) |
| *Derived: `draw_statistics`* | **766** | Regime-segmented uniformity, sum & lag-1 diagnostics (`13` main, `0` bonus, `4` sum, `0` lag-1 BH-FDR rejections) |
| *Bibliography CSV* | **296** | API-verified scholarly corpus (`1954–2026`: 249 journal articles, 38 preprints, 9 books/other; `abstract_snippet` removed for copyright compliance) |

## Documentation & Research Reports

| Path | Contents |
| --- | --- |
| [`docs/CODEBOOK.md`](CODEBOOK.md) | Machine-generated column dictionary via live DuckDB `DESCRIBE` across all 24 canonical tables, 3 derived tables & 5 SQL views |
| [`docs/DATACARD.md`](DATACARD.md) | Geographic coverage skew, methodological caveats, privacy anonymization & limitations |
| [`docs/THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Complete upstream CC BY 4.0 / CC0 / US Federal PD / official `public_facts_only` attributions & license scope |
| [`docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`](EXCLUSIONS_AND_LICENSE_AUDIT.md) | Per-source rights audit of all 886 draw sources, excluded mirrors/ToS hosts & clean-room reproduction commands |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](../research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | Regime-segmented uniformity census across all 4 BH-FDR families (main, bonus, sum, lag-1), El Gordo (`1812–2026`) & Italy 11-wheel Lotto (`1871–2026`) |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](../research/NOVEL_EMPIRICAL_STUDIES.md) | Evidence-tiered Lottery Gini, dated matrix-only Jackpot Fatigue (incl. fixed 1990 cohort), unified `(game_id, regime_id)` Conscious Selection Tax, observed-RTP ecological Double Regressivity (with Brazil LOO), and Jackpot Haircut decomposition |
| [`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](../research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) | Decomposed state fiscal capture, non-nested game profitability, era-resolved hardware comparisons, digital shares & ticket affordability |
| [`research/WAVE4_GRAND_FINALE_SYNTHESIS.md`](../research/WAVE4_GRAND_FINALE_SYNTHESIS.md) | Trimmed/untrimmed/unconditional/pure-gross macro-shock FE models, retrospective 2020 COVID split, mixed-vintage unclaimed prizes (`$3.12B`), charity vs. national market comparisons & governance census |
| [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](../research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) | Audited verification dossiers for `cn_dlt` (`962/962` archived `500.com`), `lt_jega`, `lv_keno`, `ci_loto_bonheur_5_90` & `au_super_66` |
| [`research/WAVE4_NEW_ANOMALIES_FORENSICS.md`](../research/WAVE4_NEW_ANOMALIES_FORENSICS.md) | Audited verification dossiers (`22,280/22,283` strict matches across `429,046` fields) for `ca_ontario_daily_keno`, `de_spiel_77`, `ca_quebec_banco` & `ua_keno` |
| [`research/DATA_COMPLETENESS_AUDIT.md`](../research/DATA_COMPLETENESS_AUDIT.md) | Automated fail-loud integrity report covering all 24 PKs, 42 FK edges, main/bonus bounds, shared-draw uniqueness & legal guards |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](../research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | Wave-2 historical literature frontier map (`296` works, `1954–2026`) & competitive audit (crediting Zhang 2026 `doi:10.5281/zenodo.23578009` on `cn_dlt`) |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](../research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Wave-1 historical synthesis (`205 BCE – 2025`), mechanic archetypes & forensic typology |

## Clean-Room Reproduction (Tested on Python 3.12.14, macOS arm64)

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. Build database (use --mode zenodo_core when rebuilding from the Zenodo Core archive;
#    use --mode local_full inside a local research checkout containing all staged mirrors):
PYTHONPATH=. python pipeline/transform/build_database.py --mode local_full --out-dir .

# 2. Run all hardened statistical & empirical studies:
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py
PYTHONPATH=. python pipeline/analysis/run_wave4_studies.py

# 3. Run fail-loud integrity & legal validation (exits non-zero on ANY failure):
PYTHONPATH=. python pipeline/validate.py --mode local_full 
```

> **Reproducibility Note (Numeric Equivalence vs. Byte Identity):** All 27 database tables reproduce identically row-for-row from the shipped `data/staged/` files (with consistent empty-string `""` normalization for text columns across DuckDB, Parquet, and CSV); BLAS/LAPACK floating-point OLS regressions (`conscious_selection_by_sphere.csv`) reproduce to IEEE-754 machine precision (`< 1e-13`) across platforms. Creation-time local-to-Core filtering provenance and exclusion counts are preserved in `data/curated/build_origin_audit_log.json` and `data/curated/build_origin_excluded_draw_sources.csv`, separate from clean-room rebuild diagnostics in `data/curated/remediation_log.json` and `data/curated/zenodo_core_excluded_draw_sources.csv`.

## How to Cite

Machine-readable citation metadata is provided in [`CITATION.cff`](../CITATION.cff) (supported natively by GitHub's *Cite this repository* button and Zenodo).

- **Version 1.0.0 DOI:** [10.5281/zenodo.25602276](https://doi.org/10.5281/zenodo.25602276)
- **Concept DOI (all versions):** [10.5281/zenodo.25602275](https://doi.org/10.5281/zenodo.25602275)

**APA 7th:**
> Treny Ortega, A. (2026). *Lottery Atlas — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)* (Version 1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25602276

**BibTeX:**
```bibtex
@dataset{treny_ortega_2026_lottery_atlas_v1,
  author       = {Treny Ortega, Alejandro},
  title        = {{Lottery Atlas — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.0.0},
  doi          = {10.5281/zenodo.25602276},
  url          = {https://doi.org/10.5281/zenodo.25602276}
}
```

## Licence & Attribution

- **Code (`pipeline/*.py`):** [MIT License](../LICENSE)
- **Original Curated Compilation, Staged Inputs, Audit Metadata, Schema & Documentation (`data/curated/`, `data/staged/`, `data/db/`, `docs/`, `research/`):** [CC BY 4.0](../LICENSE) — preserve upstream attributions in [`docs/THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). Historical winning-number sequences from official lottery agencies are included as `public_facts_only`.
