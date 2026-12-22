# Lottery Atlas v1.0.0 — Third-Party Notices & Attributions

In compliance with **CC BY 4.0 §3**, **CC0 1.0**, **MIT**, **ISC**, and public-sector open-data terms, this file documents all upstream open-licensed and public-domain sources incorporated into the **Lottery Atlas Zenodo Core v1.0.0** release.

## 1. Macroeconomic, Country Taxonomy & Foreign-Exchange Sources

- **World Bank Open Data API** (`CC BY 4.0`): Country metadata, GDP, GDP per capita, population, PPP indicators, Gini index (`SI.POV.GINI`), unemployment, CPI inflation, and official FX (`PA.NUS.FCRF`). Source: https://data.worldbank.org/
- **United Nations Statistics Division (UNSD) M49 Standard Country/Area Codes**: Multilingual EN/ES region, subregion, and ISO code mappings replacing `mledoze/countries` (ODbL 1.0). Source: https://unstats.un.org/unsd/methodology/m49/overview/
- **ISO 4217 Maintenance Agency (SIX Group)**: Official currency codes. Source: https://www.six-group.com/en/products-services/financial-information/data-standards.html
- **U.S. Department of the Treasury — Fiscal Data API (`rates_of_exchange`)** (`US Federal Public Domain, 17 U.S.C. § 105`): Open FX replacements for non-World-Bank currencies (replacing non-redistributable ExchangeRate-API). Source: https://fiscaldata.treasury.gov/
- **U.S. Census Bureau — Annual Survey of State Government Finances (`GS00STATEFIN02`) & State Government Tax Collections (`STC T00`)** (`US Federal Public Domain, 17 U.S.C. § 105`). Source: https://www.census.gov/
- **U.S. Bureau of Labor Statistics (BLS) CPI-U (`CUUR0000SA0`)** (`US Federal Public Domain, 17 U.S.C. § 105`).
- **European Central Bank (ECB) Euro Foreign Exchange Reference Rates** (`ECB Reuse Policy`).

## 2. Official National & State Lottery Open-Data Portals

Official historical draw records included in Zenodo Core originate directly from state/national lottery agencies and government open-data portals (including `data.ny.gov`, `data.ct.gov`, `datos.gov.co`, Virginia, Texas, Florida, Massachusetts, North Carolina, Washington, California, Colorado, Oregon, Illinois, Ohio, Missouri, Indiana, Kansas, Nebraska, New Jersey, Maryland, Delaware, DC, Maine, Georgia, South Carolina, Tennessee, Kentucky, Louisiana, Puerto Rico, Brightstar/ADM Italy, FDJ France, Veikkaus Finland, Szerencsejáték Hungary, WestLotto & Lotto Bayern Germany, ONCE Spain, Norsk Tipping Norway, Win2day Austria, Loterija Slovenije, Swisslos Switzerland, Santa Casa Portugal, Lotterywest Australia, Singapore Pools, Donghaeng Korea, LONACI Ivory Coast, NLA Ghana, LONATO Togo, LONASE Senegal, LOTENAL Mexico, etc.). Official winning-number sequences are uncopyrightable public historical facts.

## 3. Open-Licensed Community Draw Datasets (CC0 / CC BY 4.0 / MIT / ISC)

- **MBNet Poland (`www.mbnet.com.pl/bazy-losowan`)** — Explicit **`CC0 1.0`** (*"Dane na licencji CC0: wolno je pobierać i wykorzystywać bez ograniczeń"*), 40,823 Polish draw records.

### Hugging Face Datasets (`CC BY 4.0` verified via HuggingFace API)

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

### Permissive Open-License GitHub Repositories (Verified License Covering Data)

| Repository                                | License   | URL                                                        |
|:------------------------------------------|:----------|:-----------------------------------------------------------|
| `MRJonam91/millionday`                    |           | https://github.com/MRJonam91/millionday                    |
| `daowa89/lottery-archive`                 |           | https://github.com/daowa89/lottery-archive                 |
| `erseler/scrap-superloto`                 |           | https://github.com/erseler/scrap-superloto                 |
| `federicodiluca/la-scimmia-vince`         |           | https://github.com/federicodiluca/la-scimmia-vince         |
| `pawn002/lotto-research`                  |           | https://github.com/pawn002/lotto-research                  |
| `remo65588-boop/lottolens-ph-public-data` |           | https://github.com/remo65588-boop/lottolens-ph-public-data |
| `vietvudanh/vietlott-data`                |           | https://github.com/vietvudanh/vietlott-data                |

## 4. Bibliographic & Archival Media Metadata Pointers

- **Crossref, OpenAlex, arXiv & Zenodo APIs** (`CC0` bibliographic metadata): Used to construct `research/ACADEMIC_LITERATURE.csv` and `research/ACADEMIC_LITERATURE_W2_EXPANSION.csv`. Publisher `abstract_snippet` text has been stripped from all released CSVs; DOIs and bibliographic fields are preserved.
- **Wikimedia Commons Metadata Index (`archival_media_manifest.csv`):** Contains **metadata pointers only** (file URL, author credit, license tag, license URL, dimensions). Zero third-party image files or thumbnails are bundled in Zenodo Core. Downstream users who fetch individual images must comply with each file's listed license (including **CC BY-SA 3.0 / 4.0** share-alike requirements on 173 entries).
- **Wikipedia & Wikidata Research Provenance:** Original analytical summaries in `historical_timeline`, `cultural_traditions_catalog`, `civic_projects_funded`, and `famous_cases_dossier` are newly authored syntheses; raw Wikipedia HTML/API snapshots (`open_cc_by_sa`) are excluded from the CC BY 4.0 deposit and retained as reference pointers only.
