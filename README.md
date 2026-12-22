# Lottery Atlas — Global National Lotteries Database

**World National Lotteries: History, Traditions, Economics & Historical Draw Distributions.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Project status:** Phase 1 — Global multi-agent data acquisition, historical harmonization, statistical distribution analysis, and Zenodo-ready relational database construction. The static editorial web atlas (inspired by [*Flags, Year by Year*](https://aleetreny.github.io/Computational-Vexillology/)) will be built on top of the frozen curated dataset in Phase 2.

## Vision

A global, open, scientifically rigorous repository documenting **national lotteries across all sovereign states and major territories**, designed to answer four comparative questions:

1. **History & Cultural Traditions:** How national lotteries emerged from 15th-century Flemish town raffles, 16th-century Italian *Lotto*, 18th-century Dutch/Spanish/Mexican state charters, and 20th-century welfare monopolies to modern supranational games — alongside rituals (*El Gordo* and the *Niños de San Ildefonso*, Italy's *Smorfia*, Japan's *Nenmatsu Jumbo*, Thailand's bi-monthly *huay*, Brazil's *Mega da Virada*, Netherlands' *Oudejaarstrekking*).
2. **Comparative Economics & Redistribution:** How much money each nation wagers and distributes in prizes (nominal, USD, per-capita, % of GDP), payout ratios (RTP), taxation of winnings, jackpot concentration vs. broad redistribution, and public causes funded.
3. **Taxonomy of Game Mechanics:** Why some countries play $k/N$ matrix draws (6/49, 5/50+2/12, 5/69+1/26, 5/90), others rely on passive pre-printed ticket raffles (*billetes/décimos*), and how matrix expansions ("jackpot fatigue engineering") altered odds over decades.
4. **Statistical Distribution of Historical Draws:** A massive, harmonized multi-country database of historical winning numbers segmented strictly by **rule regime**, enabling rigorous uniformity, ending-digit (*terminaciones*), sum, spacing, independence, and anomaly diagnostics with multiple-testing control (Benjamini–Hochberg FDR).

## Repository Layout

| Path | Contents |
| --- | --- |
| [`docs/CONTEXTO_Y_VISION.md`](docs/CONTEXTO_Y_VISION.md) | Product vision, aesthetic DNA (Flags-inspired archival minimalism), and Phase 2 web exploration notes |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md) | Canonical 9-table relational data contract, provenance rules, and Zenodo codebook blueprint |
| [`pipeline/schema.py`](pipeline/schema.py) | Shared Python schema definitions, validators, and SHA-256 provenance registry |
| [`pipeline/collectors/`](pipeline/collectors/) | Reproducible per-region / per-domain data collectors |
| [`pipeline/transform/`](pipeline/transform/) | Unification ETL building `data/db/lottery_atlas.duckdb` and `data/curated/` Parquet/CSV exports |
| [`pipeline/analysis/`](pipeline/analysis/) | Regime-aware statistical randomness, uniformity, and cross-country comparative economics engine |
| [`research/`](research/) | Data completeness audits, literature synthesis, and statistical findings |
| `data/raw/` | Local verbatim raw downloads (gitignored, tracked via `sources_manifest.csv` SHA-256 hashes) |
| `data/curated/` | Canonical normalized tables ready for DuckDB, web export, and Zenodo archival |
| `data/db/` | Unified local DuckDB database (`lottery_atlas.duckdb`) |

## Environment

```sh
source .venv/bin/activate
python pipeline/transform/build_database.py
python pipeline/analysis/run_statistics.py
```

## Licence & Attribution

- Original compilation, harmonization scripts, documentation, and statistical code: **MIT** (code) and **CC BY 4.0** (curated metadata, historical synthesis, and derived statistics).
- Raw historical draw results are uncopyrightable public historical facts; third-party source terms and URLs are preserved per record in `sources_manifest.csv` to enforce clean license separation prior to Zenodo publication.
