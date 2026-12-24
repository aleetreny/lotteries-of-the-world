> This is the guide that comes with the [Zenodo file](https://doi.org/10.5281/zenodo.25611722). File paths are those of that file. In this repository the tables are in [`data/curated/`](../data/curated), and what is missing is in [`missing_draws.csv`](missing_draws.csv).

# Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries

Version 2.0.0. By Alejandro Treny Ortega, University College London ([ORCID 0009-0006-5270-0481](https://orcid.org/0009-0006-5270-0481)).

A database of the national lotteries of 223 countries and territories: 3,424,097 draws from 529 games, 1812-12-18 to 2026-12-24, with the rules, prices, odds, money, laws, history and customs around them.
You can look through it at https://aleetreny.github.io/lotteries-of-the-world/. The code that collects and joins the data is at https://github.com/aleetreny/lotteries-of-the-world.

## Open it

`data/lotteries_of_the_world.duckdb` holds every table, ready to query:

```python
import duckdb
con = duckdb.connect("data/lotteries_of_the_world.duckdb", read_only=True)
con.sql("select draw_date, main_numbers from draws where game_id = 'es_la_primitiva' order by 1 desc limit 5")
```

The same tables are in `data/tables/` as CSV and Parquet, and the draws in `data/draws/`. In pandas, read the CSV files with `keep_default_na=False`: the code for Namibia is `NA`.

## The draws, in three files by what their source allows

| File | Rows | Websites | What the source says |
| --- | ---: | ---: | --- |
| `draws_open_licence` | 918,302 | 16 | The source gives an open licence or says in writing that the data may be reused with credit. |
| `draws_official_no_prohibition` | 600,180 | 55 | The lottery itself or a public body. No open licence, and no rule against republishing results was found. |
| `draws_unclear_terms` | 1,939,051 | 68 | Another website, or an official one with vague or partial terms. No permission, and no explicit prohibition was found. |

Together they are the `draws` table of the database (3,457,533 rows; 33,436 are the same draw sold in a second country, marked `is_primary_record = false`).
Each draw carries a `source_id`. `data/draw_sources.csv` lists each source with its address, what its terms say and how many draws come from it.

**Check the source before you reuse the last two files.** We looked for a rule against republishing and did not find one. That is not a licence, and terms can change. If you need draws with written permission only, use `draws_open_licence`.

## What is not here

- 156,462 draws from 183 games whose only source we found forbids republishing in writing. They are listed by game in `data/missing_draws.csv`, with the reason, and are not in any table or statistic of this package. 374,663 single values (a jackpot, a number of winners, a draw number, the order of the balls) were left blank for the same reason.
- Games with no list of draws, and years before our first draw. They are in the same file.
- The original files. `sources_manifest` gives the address, date and SHA-256 of each one.
- The code that collects the data. It is on GitHub.

## Tables

| Table | Rows | What it holds |
| --- | ---: | --- |
| `countries` | 225 | who runs the lottery, legal status, tax, population, GDP |
| `operators` | 280 | who runs each lottery |
| `operator_financials` | 1,146 | sales, prizes and good causes by operator and year |
| `games` | 608 | rules, odds, price, start and end |
| `game_rule_regimes` | 871 | every change of rules, with dates |
| `historical_timeline` | 460 | moments in lottery history |
| `draws` | 3,457,533 | every draw |
| `sources_manifest` | 3,413 | every source file: address, date, SHA-256, terms |
| `prize_tiers` | 707 | what each prize category pays and its odds |
| `jackpot_records` | 192 | record prizes |
| `civic_projects_funded` | 193 | works paid for by lotteries |
| `cultural_traditions_catalog` | 190 | customs, dream books, lucky numbers |
| `archival_media_manifest` | 343 | pointers to pictures on Wikimedia Commons, with author and licence |
| `macro_indicators_ppp` | 217 | income, prices and inequality by country |
| `state_fiscal_capture` | 127 | what each state earns from its lottery |
| `game_profitability_economics` | 225 | sales, prizes and margin game by game |
| `draw_hardware_and_rng` | 262 | machines, balls and random generators |
| `participation_and_demographics` | 78 | who plays and how much |
| `ticket_price_history` | 336 | how prices changed |
| `famous_cases_dossier` | 100 | frauds, flukes and lawsuits, private people anonymised |
| `lottery_regulation_and_governance` | 152 | laws, regulators, whether winners can stay anonymous |
| `unclaimed_prizes_and_payout_rules` | 72 | prizes nobody collected and deadlines |
| `macro_shock_longitudinal_panel` | 594 | sales through recessions and the pandemic |
| `charity_and_postcode_lotteries` | 40 | lotteries run for charity |
| `draw_statistics` | 757 | tests of randomness, one row per game and set of rules |
| `ball_frequencies` | 30,036 | how often each ball came out |
| `terminaciones_statistics` | 350 | last digits of raffle tickets |

`data/tables/` has some more CSV files with the results of the studies in `research/`. `docs/CODEBOOK.md` explains every column. `docs/DATACARD.md` tells what to be careful with. `CHECKSUMS.sha256` has the SHA-256 of every file.

## Run the statistics again

```sh
pip install -r requirements.txt
PYTHONPATH=. python -m pipeline.analysis.run_statistics --db data/lotteries_of_the_world.duckdb --curated-dir data/tables
```

## What changed from version 1

- 681,054 draws from 118 games became 3,424,097 from 529.
- Sources with unclear terms are in, credited one by one and in their own file. Version 1 left them out.
- Some official lotteries of version 1 were read again and forbid republishing. Their draws now come from another source or are out.
- New name, and one database file instead of a rebuild from staged inputs.

## Licence

Our own work (how the data is chosen, joined, corrected and described, the tables we wrote and the texts) is under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The code is under MIT. **Neither covers what belongs to others.** Winning numbers are facts and we claim no right over them. Data from Wikipedia and datos.gov.co stays under CC BY-SA 4.0, data from 20minutos.es under CC BY-SA 2.1 ES, and data from datos.gob.do under ODbL 1.0. Credits are in `docs/THIRD_PARTY_NOTICES.md`.

If you run one of these sources and want your data out, open an issue on GitHub and it will be removed from the next version and from the website.

## Cite

> Treny Ortega, A. (2026). *Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries* (Version 2.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25611722
