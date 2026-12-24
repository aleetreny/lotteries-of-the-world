<p align="right">English | <a href="README.es.md">Español</a></p>

<a href="https://aleetreny.github.io/lotteries-of-the-world/"><img src="docs/img/cover.jpg" alt="The home page: the goddess Fortuna, blindfolded, in front of a wheel with one spoke for every country"></a>

# Lotteries of the World

Every national lottery in the world: its games, its history, its customs, its money and its winning numbers. Each spoke of the wheel is a country. Spin it and Fortuna, blindfolded, picks one.

**[Open the website](https://aleetreny.github.io/lotteries-of-the-world/)** or **[download the data from Zenodo](https://zenodo.org/records/25611722)**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25611722.svg)](https://doi.org/10.5281/zenodo.25611722)

## What is inside

| | |
| --- | --- |
| **223** countries and territories | who runs the lottery, since when, and where it is banned |
| **608** games | rules, odds, prices and how they changed |
| **3,580,559** draws counted | from 1812 to today, checked for lucky numbers (there are none) |
| **460** moments in history | from Han China to the present |
| **190** customs | dream books, singing children, unlucky numbers |
| **100** famous cases | frauds, flukes and people who did the maths |
| **193** works | walls, bridges and museums paid for with tickets |
| **343** pictures | from Wikimedia Commons, each with its author |

Everything is in English and Spanish. On a phone it works like an app, and you can add it to your home screen.

![Four phone screens: the wheel, Japan, El Gordo de Navidad and a calendar of customs](docs/img/phone.jpg)

## How to cite

The website has a [page that copies the citation for you](https://aleetreny.github.io/lotteries-of-the-world/#/citar), as text, BibTeX or RIS. Or take it from here.

**The data**

> Treny Ortega, A. (2026). *Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries* (Version 2.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25611722

**The website**

> Treny Ortega, A. (2026). *Lotteries of the World* [Website]. https://aleetreny.github.io/lotteries-of-the-world/

<details>
<summary>BibTeX</summary>

```bibtex
@dataset{treny_ortega_2026_lottery_data,
  author       = {Treny Ortega, Alejandro},
  title        = {{Lotteries of the World — Draws, Games, Money, Rules and History of National Lotteries}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {2.0.0},
  doi          = {10.5281/zenodo.25611722},
  url          = {https://doi.org/10.5281/zenodo.25611722}
}

@misc{treny_ortega_2026_lotteries_of_the_world,
  author       = {Treny Ortega, Alejandro},
  title        = {{Lotteries of the World}},
  year         = 2026,
  howpublished = {Website},
  url          = {https://aleetreny.github.io/lotteries-of-the-world/}
}
```

</details>

Made by [Alejandro Treny Ortega](https://orcid.org/0009-0006-5270-0481), University College London.

## The data, and what differs from place to place

- **Zenodo** holds the version to cite and reuse: the full database with 3,424,097 draws from 529 games. They come in three files, by what each source allows. Every draw names its source.
- **The website** lists the same 3,424,097 draws one by one, and shows figures worked out from 3,580,559. The other 156,462 come from sources that forbid republishing their results, so those games show their statistics and a link to the source.
- **[`data/curated/`](data/curated)** has the tables as CSV, without the individual draws.

Tables, checks and known limits are in the [dataset guide](docs/DATASET.md), the [codebook](docs/CODEBOOK.md) and the [data card](docs/DATACARD.md). How each source was judged is in the [licence audit](docs/EXCLUSIONS_AND_LICENSE_AUDIT.md).

## Find your way around

| Folder | Contents |
| --- | --- |
| [`web/`](web) | The website. Plain HTML, CSS and JavaScript, nothing to build |
| [`data/curated/`](data/curated) | The tables, as CSV |
| [`docs/`](docs) | Dataset guide, codebook, data card and licences |
| [`research/`](research) | Findings, studies and audits |
| [`pipeline/`](pipeline) | The Python that collects, joins and checks the data |

To run the website on your computer:

```sh
git clone --depth 1 https://github.com/aleetreny/lotteries-of-the-world.git
cd lotteries-of-the-world
python3 -m http.server 4173 -d web    # then open http://localhost:4173
```

## Licence

Code is [MIT](LICENSE). Text, tables and illustrations are [CC BY 4.0](LICENSE): use them freely, with credit. Each photograph keeps its own author and licence, shown beside it. Winning numbers are facts and belong to nobody; their sources are credited on every game's page and in [the list of credits](docs/THIRD_PARTY_NOTICES.md). Some sources give no terms or unclear ones: check them before you reuse their data.

Found a mistake? [Open an issue](https://github.com/aleetreny/lotteries-of-the-world/issues).
