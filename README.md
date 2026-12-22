# Lottery Atlas — Global National Lotteries Database

**World National Lotteries: History, Traditions, State Fiscal Capture, Game Profitability, Macro-Shock Resilience, Governance, Unclaimed Prizes, Charity Ecosystems, Hardware Forensics & 3 Million Historical Draws.**

By [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481) (University College London).

> **Project status:** **Phase 1 COMPLETE (Waves 1–4 Grand Finale)** — **31 specialist acquisition & forensic agents** completed with **0 foreign-key violations across 24 canonical tables**, **0 unassigned regimes**, **0 `unknown` tax regimes & 0 `none_known` lottery statuses across all 224 jurisdictions**, and **1,812 / 1,812 raw primary archives (`2.46 GB`) verified 100% by SHA-256**. Ready for Zenodo Core packaging and Phase 2 archival static web atlas (inspired by [*Flags, Year by Year*](https://aleetreny.github.io/Computational-Vexillology/)).

## Unified Database Snapshot (`data/db/lottery_atlas.duckdb` — 120 MB, 24 Canonical Tables + Analytical Views)

| Table | Verified Rows | Coverage |
| --- | ---: | --- |
| `draws` | **3,008,348** | **573** games across **120 jurisdictions** & **46/46 active US lottery states+DC** (`1812-12-18` to `2026-12-22`, **215 years**); **306,217** draws with verified `jackpot_winners` (**44 jurisdictions**); **100%** regime-matched |
| `countries` | **224** | **100.0% planetary legal & tax completion** (`0` `unknown` tax regimes, `0` `none_known` lottery statuses, `0` `unknown` monopoly models) + World Bank macro & FX |
| `operators` | **275** | WLA, European Lotteries, CIBELAE, ALA, all 46 US lottery jurisdictions, and newly activated national operators across Africa, Caribbean, Asia & Europe |
| `operator_financials` | **1,146** | Multi-year audited sales, prizes paid, good causes & RTP across **62 economies** (`GROSS_SALES` vs. `GGR_REVENUE` cleanly separated) |
| `games` | **582** | Active & iconic historical national/subnational lotteries across all 6 inhabited continents |
| `game_rule_regimes` | **796** | Exact historical ball-matrix and ticket-pool windows with `math.comb` combinatorics |
| `historical_timeline` | **469** | Verified global milestones (`205 BCE` Han Dynasty to `2026`) across **113 jurisdictions** |
| `state_fiscal_capture` | **127** | **"Double-Dip / Triple-Dip" State Fiscal Capture Audit**: **82 sovereign nations/territories** + **all 45 US lottery states** decomposed into direct transfer + operator tax + winner tax clawback & `% of gov tax revenue` |
| `game_profitability_economics` | **225** | Game-by-game & product-category profitability across **42 countries** (`draw_lotto` vs. `instant_scratch` vs. `daily_digits` vs. `passive_raffle` vs. `keno` vs. `sports_betting` vs. digital e-Instants) |
| `draw_hardware_and_rng` | **262** | Global draw hardware, ball physics, manufacturer (`Smartplay`, `Akanis/WinTV`, `Ryo Catteau`, `SELAE`, `Szrek2Solutions`, UK `ERNIE 5` & Wiesbaden optical QRNGs), and RNG migrations across **78 jurisdictions** |
| `participation_and_demographics` | **78** | Adult participation surveys (`22`), online/digital shares (`26`: `0%` China to `81%` Norway), **9 verified Quick-Pick % countries**, retail POS density, and **8 peer-reviewed Suits Regressivity Indices** |
| `ticket_price_history` | **336** | Nominal, CPI-adjusted real 2025-USD, and **wage-minutes affordability** milestones across **99 flagship games & 78 jurisdictions (`1812–2026`)** |
| `famous_cases_dossier` | **100** | Exact 100-case living museum of scandals, syndicates, physical anomalies & landmark economic natural experiments across **29 jurisdictions** (DOI-verified via Crossref/OpenAlex) |
| `lottery_regulation_and_governance` | **152** | **106 sovereign/territories + all 46 US lottery jurisdictions**: legal age (`16`–`21`), winner anonymity vs. public disclosure, claim deadlines (`30`–`1,095` days), online legality, Nordic mandatory player ID, and live-parsed WLA RG levels (`51` L4 nations + `8` L4 US states) |
| `unclaimed_prizes_and_payout_rules` | **72** | **$3.12B–$3.97B/yr** verified global floor of expired prizes (`37` annual aggregates) + **35 world-record permanently unclaimed tickets** (`$197.5M` CA, `$138M` OH, `£63.84M` UK, `CAD $70M` CA, `R$162.6M` BR) |
| `macro_shock_longitudinal_panel` | **594** | **54-year annual macro panel (`1973–2026`, 44 countries)** paired with World Bank real GDP growth, unemployment & CPI testing the **2009 Great Recession** & **2020 COVID-19 shock** |
| `charity_and_postcode_lotteries` | **40** | Parallel charity & postcode lottery ecosystem (**Novamedia Postcode Lotteries** `$16.38B` cum., `ONCE`, `Aktion Mensch`, `UK NS&I Premium Bonds`, `Irish Sweepstake`, Australia Art Unions, Canada Hospital Lotteries — `$30.57B` cum.) |
| `prize_tiers` | **707** | Complete statutory prize-tier payout tables across **107 flagship games** (**102** complete for exact **Global Lottery Gini** across **65 countries**) |
| `jackpot_records` | **192** | Verified global top & national-record jackpots across **63 countries** (advertised vs. cash vs. post-tax net USD) |
| `civic_projects_funded` | **193** | Geolocated civic monuments, museums, universities, hospitals & Olympic venues built by lotteries (`1441–2025`, **97 countries**) |
| `cultural_traditions_catalog` | **190** | Structured rituals, annual super-draws, dream-book numerology & superstitions across **126 jurisdictions** |
| `archival_media_manifest` | **343** | Live-harvested **Wikimedia Commons** open-license images (`1593–2026`, **89 countries**) |
| `macro_indicators_ppp` | **217** | World Bank PPP GDP/capita, PPP conversion factors, **168** income Gini coefficients, adult & urban demographics |
| `sources_manifest` | **1,812** | Verbatim raw primary source archives (**2.46 GB** local under `data/raw/`, **1,812/1,812** SHA-256 verified) |
| `ACADEMIC_LITERATURE_W2_EXPANSION` | **296** | API-verified peer-reviewed papers & monographs (`1960–2026`, OpenAlex + Crossref + arXiv + Zenodo) |

## Research Reports & World-First Empirical Outputs

| Path | Contents |
| --- | --- |
| [`research/WAVE4_GRAND_FINALE_SYNTHESIS.md`](research/WAVE4_GRAND_FINALE_SYNTHESIS.md) | **Wave-4 Grand Finale Synthesis**: 54-Year Recession/COVID econometrics ($\beta_{\text{GDP}}=+1.33, p<0.0001$ + 2009 Lipstick cushion $+7.84$ pp $p=0.0002$ + 2020 pure-lottery digital vs. lockdown split), $3.1B–$4.0B Unclaimed Economy, Charity vs. State conversion gap (`33.0%` vs `17.1%`, $p=0.0002$), 152-jurisdiction Anonymity/Governance census, 6-Sphere Conscious Selection Tax (incl. Africa), and 262-game Hardware census |
| [`research/WAVE4_NEW_ANOMALIES_FORENSICS.md`](research/WAVE4_NEW_ANOMALIES_FORENSICS.md) | Dual-source audit of **18,645 draws (>319k balls)** confirming all 4 Wave-3 anomalies: Germany ZDF Mainz `de_spiel_77` Tubes 2–7 ($p=1.29\times10^{-31}$, 4 clean controls), Ukraine `ua_keno` First-Ball `Pos 1` incomplete mixing ($p=1.60\times10^{-24}$), Ontario `ca_ontario_daily_keno` (`2020–2024` $p=7.37\times10^{-52}$, normalized `2025`), and Québec `ca_quebec_banco` physical *boulier* era vs. 2016 RNG |
| [`research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](research/WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) | State fiscal capture (`82` sovereign nations + `45` US states), Game Profitability Paradox (`draw_lotto` 2.0× profit over scratch-offs on equal sales; US digital e-Instants compression to 79–87% RTP), and 314× Wage-Minutes Affordability Divide |
| [`research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md`](research/WAVE3_ANOMALY_FORENSIC_VERIFICATION.md) | Dual-source forensic confirmation of all 4 Wave-2 anomalies (`lt_jega` 4-column stratification $r=-0.840$, `lv_keno` 10-ball block depletion on `latloto.lv`, `ci_loto_bonheur` Digital vs. 3 clean controls, `au_super_66` 6-barrel batch bias verified via NLA Trove) |
| [`research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md`](research/FRONTIER_LITERATURE_AND_NOVELTY_AUDIT.md) | 4-discipline literature frontier map (`296` papers), live Zenodo/Kaggle/Web competitive audit (crediting Mingjie Zhang 2026 on `cn_dlt`), and adversarial kill-test of 7 flagship questions |
| [`research/NOVEL_EMPIRICAL_STUDIES.md`](research/NOVEL_EMPIRICAL_STUDIES.md) | **Five world-first empirical results**: Global Lottery Gini (`102` flagships / `65` countries), 70-Year Jackpot Fatigue Arms Race (`109` multi-regime games), Cross-Cultural Conscious Selection Tax (`55,856` winning draws across **6 spheres incl. Africa**), Double Regressivity (`r = -0.65, p < 0.002`), and Global Jackpot Tax/Annuity Illusion (`192` records) |
| [`research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md`](research/STATISTICAL_AND_COMPARATIVE_FINDINGS.md) | Planetary regime-segmented uniformity census (**751 regimes across 562 games**, Joe 1993 correction + BH-FDR, 13 BH-FDR rejections with 0 scraper artifacts), El Gordo `1812–2026`, and Italy 11-wheel Lotto `1871–2026` |
| [`research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md`](research/HISTORICAL_AND_ACADEMIC_SYNTHESIS.md) | Five institutional diffusion waves (`205 BCE – 2025`), 4 mechanic archetypes, and 4-class forensic scandal typology |
| [`research/DATA_COMPLETENESS_AUDIT.md`](research/DATA_COMPLETENESS_AUDIT.md) | Automated FK/PK integrity report (`0` orphans across all 24 tables), `1,812/1,812` SHA-256 checksum audit (`2.46 GB`), and Zenodo licensing tier breakdown |
| [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md) | Canonical 24-table (+ derived stats) relational data contract & Zenodo codebook blueprint |

## Reproduce Locally

```sh
source .venv/bin/activate
PYTHONPATH=. python pipeline/transform/build_database.py
PYTHONPATH=. python pipeline/analysis/run_statistics.py
PYTHONPATH=. python pipeline/analysis/run_novel_studies.py
PYTHONPATH=. python pipeline/analysis/generate_findings_report.py
PYTHONPATH=. python pipeline/analysis/run_wave3_studies.py
PYTHONPATH=. python pipeline/analysis/run_wave4_studies.py
PYTHONPATH=. python pipeline/validate.py
```

## Licence & Attribution

- Original compilation, harmonization scripts, documentation, and statistical code: **MIT** (code) and **CC BY 4.0** (curated metadata, historical synthesis, and derived statistics).
- Raw historical draw results are uncopyrightable public historical facts; third-party source URLs, SHA-256 hashes, and license tiers (`open_public_domain`, `open_cc`, `public_facts_only`) are tracked per record in `data/curated/sources_manifest.csv` prior to Zenodo release.
