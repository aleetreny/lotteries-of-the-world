# Lottery Atlas — Global National Lotteries Database

**World National Lotteries: History, Traditions, Economics & Historical Draw Distributions.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Project status:** Phase 1 complete — Global 7-agent data acquisition, historical harmonization, regime-aware statistical distribution analysis, and Zenodo-ready relational DuckDB/Parquet/CSV build (`0` FK violations, `243/243` SHA-256 raw source checksums verified). Ready for Zenodo audit/deposit and Phase 2 static editorial web atlas (inspired by [*Flags, Year by Year*](https://aleetreny.github.io/Computational-Vexillology/)).

## Database Snapshot (`data/db/lottery_atlas.duckdb`)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **612,146** | **166** games across **47** jurisdictions (`1812-12-18` to `2026-12-22`), **100%** matched to exact `game_rule_regimes` |
| `countries` | **224** | Sovereign states & key territories (World Bank GDP/pop, 99.6% FX, legal status, 142 tax regimes, 81 cultural profiles) |
| `operators` | **256** | WLA (159), European Lotteries (67), CIBELAE, ALA, US states (45), Canada, China, Japan, Australia, etc. |
| `operator_financials` | **766** | Multi-year audited sales, prizes, good causes & RTP (`GROSS_SALES` vs. `GGR_REVENUE` explicitly tagged) |
| `games` | **220** | Active & iconic historical national lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **338** | Exact historical ball-matrix and ticket-pool windows with `math.comb` combinatorics |
| `historical_timeline` | **391** | Verified global milestones (`205 BCE` Han Dynasty to `2026`) across 77 jurisdictions & 9 categories |
| `draw_statistics` | **283** | Regime-segmented uniformity tests (Joe 1993 finite-population correction + Benjamini–Hochberg FDR) |
| `sources_manifest` | **243** | Verbatim raw primary archives (`123.94 MB` local under `data/raw/`, 100% SHA-256 verified) |
| `ACADEMIC_LITERATURE` | **91** | Dual OpenAlex + Crossref verified peer-reviewed works (`100%` DOI coverage, `11,454` citations) |

## Key Reports & Documentation

| Path | Contents |
| --- | --- |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | 283-regime global uniformity audit (including the 2007–2013 China Super Lotto 14σ Rack-5 forensic finding), El Gordo 1812–2026 *terminaciones*, Italy 11-wheel Lotto, and global economic rankings |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Five institutional diffusion waves (`205 BCE – 2025`), 4 global game-mechanic archetypes, 4-class forensic scandal typology, and synthesis of 91 peer-reviewed papers |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated FK/PK integrity report, SHA-256 verification (`243/243`), and Zenodo licensing tier breakdown |
| [`research/ACADEMIC_LITERATURE.csv`](research/ACADEMIC_LITERATURE.csv) | 91 DOI-verified scholarly references in public finance, jackpot demand, behavioral selection, and statistical forensics |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md) | Canonical 9-table relational data contract & Zenodo codebook blueprint |
| [`docs/CONTEXTO_Y_VISION.md`](docs/CONTEXTO_Y_VISION.md) | Product vision and Phase 2 *Flags*-inspired archival editorial web concepts |

## Reproduce Locally

```sh
source .venv/bin/activate
PYTHONPATH=. python pipeline/transform/build_database.py
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/validate.py
```

## Licence & Attribution

- Original compilation, harmonization scripts, documentation, and statistical code: **MIT** (code) and **CC BY 4.0** (curated metadata, historical synthesis, and derived statistics).
- Raw historical draw results are uncopyrightable public historical facts; third-party source URLs, SHA-256 hashes, and license tiers (`open_public_domain`, `open_cc`, `public_facts_only`) are tracked per record in `data/curated/sources_manifest.csv` prior to Zenodo release.
