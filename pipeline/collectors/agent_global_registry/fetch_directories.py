"""Fetch supplemental country metadata, EL/WLA/CIBELAE/APLA/ALA directories, Wikipedia, and enriched Wikidata."""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import requests
from bs4 import BeautifulSoup

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_global_registry"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "LotteryAtlasResearchBot/1.0 (https://zenodo.org; open-science-dataset)",
}


def fetch(url: str, fname: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None, timeout: int = 60) -> Path | None:
    out = RAW_DIR / fname
    try:
        r = requests.get(url, params=params, headers=headers or HEADERS, timeout=timeout)
        r.raise_for_status()
        out.write_bytes(r.content)
        print(f"[OK] {fname}: {len(r.content):,} bytes from {r.url}")
        return out
    except Exception as exc:
        print(f"[ERR] {fname} ({url}): {exc}", file=sys.stderr)
        return None


def main() -> None:
    # Remove deprecated 313-byte error file if present
    dep = RAW_DIR / "restcountries_all.json"
    if dep.exists() and dep.stat().st_size < 1000:
        dep.unlink()

    # 1. mledoze/countries (canonical open-source dataset powering REST Countries) + World Bank country list
    fetch("https://raw.githubusercontent.com/mledoze/countries/master/countries.json", "mledoze_countries_all.json")
    fetch("https://api.worldbank.org/v2/country", "worldbank_countries.json", params={"format": "json", "per_page": 400})

    # 2. European Lotteries members + homepage/resources discovery
    el_mem = fetch("https://www.european-lotteries.org/members", "european_lotteries_members.html")
    el_home = fetch("https://www.european-lotteries.org/", "european_lotteries_home.html")
    fetch("https://www.european-lotteries.org/el-reports", "european_lotteries_reports.html")
    fetch("https://www.european-lotteries.org/el-statistics", "european_lotteries_statistics.html")

    # 3. World Lottery Association pages & regional associations (CIBELAE, APLA, NASPL, ALA)
    fetch("https://www.world-lotteries.org/", "wla_home.html")
    fetch("https://www.world-lotteries.org/about-wla/our-members", "wla_our_members.html")
    fetch("https://www.world-lotteries.org/services/industry-data", "wla_industry_data.html")
    fetch("https://cibelae.net/miembros/", "cibelae_members.html")
    fetch("https://www.naspl.org/nasplmembers", "naspl_members.html")
    fetch("https://www.naspl.org/sales-and-profits", "naspl_sales_and_profits.html")
    fetch("https://www.apla.org.au/members", "apla_members.html")

    # 4. Wikipedia structured references (CC BY-SA 4.0)
    fetch("https://en.wikipedia.org/wiki/Lotteries_by_country", "wikipedia_lotteries_by_country.html")
    fetch("https://en.wikipedia.org/wiki/National_lottery", "wikipedia_national_lottery.html")
    fetch("https://en.wikipedia.org/wiki/World_Lottery_Association", "wikipedia_wla.html")
    fetch("https://en.wikipedia.org/wiki/European_Lotteries", "wikipedia_el.html")

    # 5. Enriched Wikidata SPARQL: search for organizations whose label/description mentions lottery or operates a lottery
    sparql = "https://query.wikidata.org/sparql"
    wd_headers = {**HEADERS, "Accept": "application/sparql-results+json"}
    q_operators = """
    SELECT DISTINCT ?op ?opLabel ?opLabelEs ?country ?countryIso2 ?countryLabel
                    ?inception ?website ?enwiki ?eswiki
    WHERE {
      {
        ?lottery wdt:P31/wdt:P279* wd:Q189409 .
        ?lottery wdt:P137 ?op .
      } UNION {
        ?op wdt:P1056 wd:Q189409 .
      } UNION {
        ?op wdt:P31/wdt:P279* wd:Q4830453 ;
            wdt:P452 wd:Q189409 .
      } UNION {
        ?op wdt:P31 wd:Q17104352 .
      }
      OPTIONAL {
        ?op wdt:P17 ?country .
        OPTIONAL { ?country wdt:P297 ?countryIso2 . }
      }
      OPTIONAL { ?op wdt:P571 ?inception . }
      OPTIONAL { ?op wdt:P856 ?website . }
      OPTIONAL {
        ?enwiki schema:about ?op ;
                schema:isPartOf <https://en.wikipedia.org/> .
      }
      OPTIONAL {
        ?eswiki schema:about ?op ;
                schema:isPartOf <https://es.wikipedia.org/> .
      }
      OPTIONAL { ?op rdfs:label ?opLabelEs FILTER(LANG(?opLabelEs) = "es") . }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,fr,de,it,pt,nl,sv,fi,no,da,pl,cs,hu,el,ja,zh". }
    }
    LIMIT 2000
    """
    fetch(sparql, "wikidata_lottery_operators_enriched.json", params={"query": q_operators, "format": "json"}, headers=wd_headers, timeout=90)

    # Discover PDF links on EL pages if any
    if el_home and el_home.exists():
        soup = BeautifulSoup(el_home.read_text(errors="ignore"), "html.parser")
        links = sorted({a["href"] for a in soup.find_all("a", href=True) if any(k in a["href"].lower() for k in ["report", "stat", "member", "sector", "pdf"])})
        print("\nEL home relevant links:", links[:30])


if __name__ == "__main__":
    main()
