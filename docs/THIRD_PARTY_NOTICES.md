# Lottery Atlas v1.0.0 — Third-Party Notices & Attributions

In compliance with **CC BY 4.0 §3**, **CC0 1.0**, and public-sector open-data terms, this file documents all upstream open-licensed, public-domain, and official public-facts sources incorporated into the **Lottery Atlas Zenodo Core v1.0.0** release. **License Scope:** Our **CC BY 4.0** grant applies strictly to our original database compilation, relational schema, analytical code outputs, and documentation; we do not assert copyright over or sublicense third-party government/agency terms for historical winning-number facts.

## 1. Macroeconomic, Country Taxonomy & Foreign-Exchange Sources

- **World Bank Open Data API** (`CC BY 4.0`): Country names (EN/ES), ISO codes, GDP, GDP per capita, population, PPP indicators, Gini index (`SI.POV.GINI`), unemployment, CPI inflation, and official FX (`PA.NUS.FCRF`). Source: https://data.worldbank.org/
- **United Nations Statistics Division (UNSD) M49 Standard Country/Area Codes**: Multilingual EN/ES names, regions, subregions, and ISO mappings replacing `mledoze/countries` (ODbL 1.0) in both staged and curated tables. Source: https://unstats.un.org/unsd/methodology/m49/overview/
- **ISO 4217 Maintenance Agency (SIX Group)**: Official currency codes. Source: https://www.six-group.com/en/products-services/financial-information/data-standards.html
- **U.S. Department of the Treasury — Fiscal Data API (`rates_of_exchange`)** (`US Federal Public Domain, 17 U.S.C. § 105`): Open FX replacements (as of `2026-09-30`) for non-World-Bank currencies (replacing non-redistributable ExchangeRate-API in both staged and curated files; Palestine uses circulating `ILS = 3.074`). Source: https://fiscaldata.treasury.gov/
- **U.S. Census Bureau — Annual Survey of State Government Finances (`GS00STATEFIN02`) & State Government Tax Collections (`STC T00`)** (`US Federal Public Domain, 17 U.S.C. § 105`). Source: https://www.census.gov/
- **U.S. Bureau of Labor Statistics (BLS) CPI-U (`CUUR0000SA0`)** (`US Federal Public Domain, 17 U.S.C. § 105`).
- **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** (`ECB Reuse Policy`).

## 2. Official National & State Lottery Open-Data Portals (`public_facts_only` / Open Public Domain)

Official historical draw records included in Zenodo Core originate directly from government open-data portals (`data.ny.gov`, `data.ct.gov`, `datos.gov.co`) and official state/national lottery agencies whose terms contain no prohibitive copying/redistribution clause for factual winning numbers (including Virginia, Texas, Massachusetts, California, Oregon, Arizona, Illinois, Minnesota, Wisconsin, Missouri, Indiana, Iowa, Kansas, Nebraska, Oklahoma, Montana, Pennsylvania, Maryland, Delaware, DC, Maine, Vermont/Tri-State, Louisiana, Arkansas, Mississippi, West Virginia, South Carolina, Tennessee, Kentucky, Puerto Rico; delegated official vendor APIs linked directly from Georgia [`gas-v2.p1.awc.lotteryservices.net`], Rhode Island [`ris.p1.awc.lotteryservices.net`], New Mexico [`nmlotterydynamic.sks.com`], and Wyoming [`prod.game-data.gambytservices.com`]; plus international official agencies Brightstar/ADM Italy, FDJ France, Veikkaus Finland, Szerencsejáték Hungary, WestLotto & Lotto Bayern Germany, ONCE Spain, Norsk Tipping Norway, Win2day Austria, Loterija Slovenije, Swisslos Switzerland, Santa Casa Portugal, Lotterywest Australia, Singapore Pools, Donghaeng Korea, LONACI Ivory Coast, NLA Ghana, LONATO Togo, LONASE Senegal, LOTENAL Mexico, etc.). Under our Option-B conservative policy, 11 US state/MUSL hosts with restrictive ToS copying clauses (`OH, MI, FL, SD, NC, CO, CT, ID, NJ, MUSL, WA`) are excluded from Zenodo Core draws across all waves (see `docs/EXCLUSIONS_AND_LICENSE_AUDIT.md`).

## 3. Open-Licensed Community Draw Datasets (CC0 / CC BY 4.0 Explicit Data Grants)

- **MBNet Poland (`www.mbnet.com.pl/bazy-losowan`)** — Explicit **`CC0 1.0`** (*"Dane na licencji CC0: wolno je pobierać i wykorzystywać bez ograniczeń"*), 40,823 Polish draw records.

### Hugging Face Datasets (`CC BY 4.0` verified via HuggingFace API; 76 LotteryExtreme/LotteryGuru rows stripped from `lottizen`)

| Dataset                                         | License   | URL                                                                           |
|:------------------------------------------------|:----------|:------------------------------------------------------------------------------|
| `huayreview/thai-lottery-results`               | cc-by-4.0 | https://huggingface.co/datasets/huayreview/thai-lottery-results               |
| `lottizen/canada-lottery-draw-history`          | cc-by-4.0 | https://huggingface.co/datasets/lottizen/canada-lottery-draw-history          |
| `lottopredictions/elgordodelaprimitiva-results` | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/elgordodelaprimitiva-results |
| `lottopredictions/eurodreams-results`           | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/eurodreams-results           |
| `lottopredictions/eurojackpot-results`          | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/eurojackpot-results          |
| `lottopredictions/euromillions-results`         | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/euromillions-results         |
| `lottopredictions/la-primitiva-results`         | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/la-primitiva-results         |
| `lottopredictions/lotto-poland-results`         | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/lotto-poland-results         |
| `lottopredictions/mega-millions-results`        | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/mega-millions-results        |
| `lottopredictions/mini-lotto-results`           | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/mini-lotto-results           |
| `lottopredictions/powerball-results`            | cc-by-4.0 | https://huggingface.co/datasets/lottopredictions/powerball-results            |
| `lottotayo/pcso-lotto-results`                  | cc-by-4.0 | https://huggingface.co/datasets/lottotayo/pcso-lotto-results                  |

### Open-License GitHub Repositories (Explicit Data-Covering License Only; 6 Code-Only MIT/ISC Repos Excluded)

| Repository                                | License   | Attribution & Modifications (CC BY 4.0 §3)                                                        | URL                                                        |
|:------------------------------------------|:----------|:--------------------------------------------------------------------------------------------------|:-----------------------------------------------------------|
| `remo65588-boop/lottolens-ph-public-data` | CC-BY-4.0 | PCSO verified snapshot normalized to canonical 16-column `draws` schema; no draw numbers altered. | https://github.com/remo65588-boop/lottolens-ph-public-data |

## 4. Bibliographic & Archival Media Metadata Pointers

- **Crossref, OpenAlex, arXiv & Zenodo APIs** (`CC0` bibliographic metadata): Used to construct `research/ACADEMIC_LITERATURE.csv` and `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv`. Publisher `abstract_snippet` text has been stripped from all released CSVs; DOIs and bibliographic fields are preserved.
- **Wikimedia Commons Metadata Index (`archival_media_manifest.csv`):** Contains **metadata pointers only** (file URL, author credit, license tag, license URL, dimensions). Zero third-party image files or thumbnails are bundled in Zenodo Core. Downstream users who fetch individual images must comply with each file's listed license (including **CC BY-SA 3.0 / 4.0** share-alike requirements on 173 entries).
- **Wikipedia & Wikidata Research Provenance:** Original analytical summaries in `historical_timeline`, `cultural_traditions_catalog`, `civic_projects_funded`, and `famous_cases_dossier` are newly authored syntheses; raw Wikipedia HTML/API snapshots (`open_cc_by_sa`) are excluded from the CC BY 4.0 deposit and retained as reference pointers only.
