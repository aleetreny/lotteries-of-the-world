# Lottery Atlas — Global National Lotteries Database

**World National Lotteries: History, Traditions, Economics, Cultural Heritage & Historical Draw Distributions.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Project status:** **Wave 1 + Wave 2 complete** — 15 specialist acquisition & frontier-audit agents completed with **0 foreign-key violations**, **0 unassigned regimes**, and **732/732 raw primary archives (`330.8 MB`) verified by SHA-256**. Ready for Zenodo Core packaging and Phase 2 static editorial web atlas (inspired by [*Flags, Year by Year*](https://aleetreny.github.io/Computational-Vexillology/)).

## Unified Database Snapshot (`data/db/lottery_atlas.duckdb` — 55.6 MB, 14 Tables)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **1,194,051** | **260** games across **76** jurisdictions (`1812-12-18` to `2026-12-22`, 215 years); **168,292** draws with `jackpot_winners` (`21` jurisdictions); **100%** regime-matched |
| `countries` | **224** | Sovereign states & key territories (World Bank GDP/pop, 99.6% FX, legal status, **95.1% tax-regime resolution** [only 4 unknown], **100%** monopoly & cultural coverage) |
| `operators` | **257** | WLA (159), European Lotteries (67), CIBELAE, ALA, 45 US states, Italy lottery-only operators, China, Japan, Australia, Canada, etc. |
| `operator_financials` | **843** | Multi-year audited sales, prizes paid, good causes & RTP across **61 economies** (**24** with full prizes paid & weighted RTP; `GROSS_SALES` vs. `GGR_REVENUE` cleanly separated) |
| `games` | **281** | Active & iconic historical national lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **455** | Exact historical ball-matrix and ticket-pool windows with `math.comb` combinatorics |
| `historical_timeline` | **391** | Verified global milestones (`205 BCE` Han Dynasty to `2026`) across 77 jurisdictions & 9 categories |
| `prize_tiers` | **483** | Complete statutory prize-tier payout tables across **65 flagship lotteries** (`60` complete for exact **Lottery Gini**) |
| `jackpot_records` | **192** | Verified global top & national-record jackpots across **63 countries** & **94 games** (advertised vs. cash vs. post-tax net USD) |
| `civic_projects_funded` | **100** | Geolocated civic monuments, museums, universities, hospitals & Olympic venues built by lotteries (`1441–2025`, 57 countries) |
| `cultural_traditions_catalog` | **124** | Structured rituals, annual super-draws, dream-book numerology & superstitions across **82 jurisdictions** |
| `archival_media_manifest` | **144** | Live-harvested **Wikimedia Commons** open-license images (`1593–2026`, 42 countries; **75** pure Public Domain / CC0) |
| `macro_indicators_ppp` | **217** | World Bank PPP GDP/capita, PPP conversion factors, **168** income Gini coefficients, adult & urban demographics |
| `sources_manifest` | **732** | Verbatim raw primary source archives (**330.8 MB** local under `data/raw/`, **732/732** SHA-256 verified) |
| `ACADEMIC_LITERATURE_W2_EXPANSION` | **296** | API-verified peer-reviewed papers & monographs (`1960–2026`, incl. **99** new `2020–2026` works; OpenAlex + Crossref + arXiv + Zenodo) |

## Research Reports & Novelty Frontier Outputs

| Path | Contents |
| --- | --- |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | 4-discipline literature frontier map (`296` papers), live Zenodo/Kaggle/Web competitive audit, and adversarial kill-test of 7 flagship questions |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](research/NOVEL_EMPIRICAL_STUDIES.md) | **Five world-first empirical results**: Global Lottery Gini (`60` flagships), 70-Year Jackpot Fatigue Arms Race (`85` multi-regime games), Cross-Cultural Conscious Selection Tax (`34,067` winning draws across 5 spheres), Double Regressivity (`r = -0.653, p = 0.0018`), and Global Jackpot Tax/Annuity Illusion (`192` records) |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | Planetary regime-segmented uniformity census (`440` regimes across `253` games, Joe 1993 correction + BH-FDR), crediting Zhang (2026) on China `cn_dlt` + Wave-2 official API discoveries (Ivory Coast Digital vs. Physical, Australia Super 66 `1991–2005`), El Gordo `1812–2026`, and Italy 11-wheel Lotto `1871–2026` |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Five institutional diffusion waves (`205 BCE – 2025`), 4 mechanic archetypes, and 4-class forensic scandal typology |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated FK/PK integrity report (`0` orphans), `732/732` SHA-256 checksum audit, and Zenodo licensing tier breakdown |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md) | Canonical 15-table relational data contract & Zenodo codebook blueprint |

## Reproduce Locally

```sh
source .venv/bin/activate
PYTHONPATH=. python pipeline/transform/build_database.py
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/validate.py
```

## Licence & Attribution

- Original compilation, harmonization scripts, documentation, and statistical code: **MIT** (code) and **CC BY 4.0** (curated metadata, historical synthesis, and derived statistics).
- Raw historical draw results are uncopyrightable public historical facts; third-party source URLs, SHA-256 hashes, and license tiers (`open_public_domain`, `open_cc`, `public_facts_only`) are tracked per record in `data/curated/sources_manifest.csv` prior to Zenodo release.
