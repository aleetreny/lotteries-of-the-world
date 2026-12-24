<p align="right">English | <a href="README.es.md">Español</a></p>

<a href="https://aleetreny.github.io/lotteries-of-the-world/"><img src="docs/img/cover.jpg" alt="The home page: the goddess Fortuna, blindfolded, in front of a wheel with one spoke for every country"></a>

# Lotteries of the World

Every national lottery in the world: its games, its history, its customs, its money and its winning numbers. Each spoke of the wheel is a country. Spin it and Fortuna, blindfolded, picks one.

**[Open the website](https://aleetreny.github.io/lotteries-of-the-world/)** or **[download the data from Zenodo](https://zenodo.org/records/25602276)**

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25602276.svg)](https://doi.org/10.5281/zenodo.25602276)

## What is inside

| | |
| --- | --- |
| **223** countries and territories | who runs the lottery, since when, and where it is banned |
| **583** games | rules, odds, prices and how they changed |
| **3,033,346** draws counted | from 1812 to today, checked for lucky numbers (there are none) |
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

> Treny Ortega, A. (2026). *Lottery Atlas — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)* (Version 1.0.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25602276

**The website**

> Treny Ortega, A. (2026). *Lotteries of the World* [Website]. https://aleetreny.github.io/lotteries-of-the-world/

<details>
<summary>BibTeX</summary>

```bibtex
@dataset{treny_ortega_2026_lottery_data,
  author       = {Treny Ortega, Alejandro},
  title        = {{Lottery Atlas — Global Historical, Economic, Governance and Draw-Distribution Database of National Lotteries (Zenodo Core v1.0.0)}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {1.0.0},
  doi          = {10.5281/zenodo.25602276},
  url          = {https://doi.org/10.5281/zenodo.25602276}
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

- **Zenodo** holds the version to cite and reuse: the full database with the 681,054 draws from 118 games that can be redistributed freely.
- **The website** shows figures worked out from all 3,033,346 draws, and lists 1,932,659 of them one by one. The rest come from sources that forbid republishing their results, so those games show their statistics and a link to the source.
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

Code is [MIT](LICENSE). Text, tables and illustrations are [CC BY 4.0](LICENSE): use them freely, with credit. Each photograph keeps its own author and licence, shown beside it. Winning numbers are facts and belong to nobody; their sources are credited on every game's page.

Found a mistake? [Open an issue](https://github.com/aleetreny/lotteries-of-the-world/issues).
