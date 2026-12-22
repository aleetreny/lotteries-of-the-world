"""Fetch primary API datasets for agent_global_registry (REST Countries, World Bank, FX, Wikidata)."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = REPO_ROOT / "data" / "raw" / "agent_global_registry"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS_DEFAULT = {
    "User-Agent": "LotteryAtlasResearchBot/1.0 (Open Science Dataset; contact: lottery-atlas@example.org)",
    "Accept": "application/json",
}

WIKIDATA_HEADERS = {
    "User-Agent": "LotteryAtlasResearchBot/1.0 (https://zenodo.org; open-science-dataset)",
    "Accept": "application/sparql-results+json",
}


def fetch_and_save(url: str, filename: str, params: dict[str, Any] | None = None, headers: dict[str, str] | None = None, timeout: int = 60) -> Path | None:
    out_path = RAW_DIR / filename
    try:
        resp = requests.get(url, params=params, headers=headers or HEADERS_DEFAULT, timeout=timeout)
        resp.raise_for_status()
        out_path.write_bytes(resp.content)
        print(f"[OK] {filename}: {len(resp.content):,} bytes from {resp.url}")
        return out_path
    except Exception as exc:
        print(f"[ERR] {filename} ({url}): {exc}", file=sys.stderr)
        return None


def main() -> None:
    # 1. REST Countries API
    fetch_and_save(
        "https://restcountries.com/v3.1/all",
        "restcountries_all.json",
        params={"fields": "cca2,cca3,name,translations,region,subregion,currencies,independent,unMember"},
    )

    # 2. World Bank Indicators (2015-2025 to get latest + historical FX/macro)
    wb_indicators = {
        "worldbank_gdp.json": "NY.GDP.MKTP.CD",
        "worldbank_gdp_per_capita.json": "NY.GDP.PCAP.CD",
        "worldbank_population.json": "SP.POP.TOTL",
        "worldbank_fx.json": "PA.NUS.FCRF",
    }
    for fname, ind in wb_indicators.items():
        fetch_and_save(
            f"https://api.worldbank.org/v2/country/all/indicator/{ind}",
            fname,
            params={"format": "json", "per_page": 20000, "date": "2015:2025"},
            timeout=90,
        )
        time.sleep(0.5)

    # 3. Open Exchange Rates API (latest USD rates for ~160+ currencies)
    fetch_and_save(
        "https://open.er-api.com/v6/latest/USD",
        "open_er_api_usd_latest.json",
    )

    # 4. ECB / Frankfurter historical rates (annual points / time series for USD conversions 2019-2025)
    fetch_and_save(
        "https://api.frankfurter.dev/v1/2019-01-01..2025-12-31",
        "frankfurter_fx_2019_2025.json",
        params={"base": "USD"},
        timeout=90,
    )

    # 5. Wikidata SPARQL queries
    sparql_endpoint = "https://query.wikidata.org/sparql"

    # Query 1: Instances/subclasses of lottery (Q189409)
    q_lotteries = """
    SELECT DISTINCT ?item ?itemLabel ?itemLabelEs ?country ?countryIso2 ?countryLabel
                    ?inception ?dissolved ?website ?operator ?operatorLabel
                    ?hqLabel ?enwiki ?eswiki
    WHERE {
      ?item wdt:P31/wdt:P279* wd:Q189409 .
      OPTIONAL {
        ?item wdt:P17 ?country .
        OPTIONAL { ?country wdt:P297 ?countryIso2 . }
      }
      OPTIONAL { ?item wdt:P571 ?inception . }
      OPTIONAL { ?item wdt:P576 ?dissolved . }
      OPTIONAL { ?item wdt:P856 ?website . }
      OPTIONAL { ?item wdt:P137 ?operator . }
      OPTIONAL { ?item wdt:P159 ?hq . }
      OPTIONAL {
        ?enwiki schema:about ?item ;
                schema:isPartOf <https://en.wikipedia.org/> .
      }
      OPTIONAL {
        ?eswiki schema:about ?item ;
                schema:isPartOf <https://es.wikipedia.org/> .
      }
      OPTIONAL { ?item rdfs:label ?itemLabelEs FILTER(LANG(?itemLabelEs) = "es") . }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,fr,de,it,pt,ja,zh". }
    }
    LIMIT 3000
    """
    fetch_and_save(
        sparql_endpoint,
        "wikidata_lotteries.json",
        params={"query": q_lotteries, "format": "json"},
        headers=WIKIDATA_HEADERS,
        timeout=90,
    )
    time.sleep(2.0)

    # Query 2: Lottery companies / operators (industry = lottery Q189409 OR member of WLA/EL)
    q_orgs = """
    SELECT DISTINCT ?item ?itemLabel ?itemLabelEs ?country ?countryIso2 ?countryLabel
                    ?inception ?dissolved ?website ?hqLabel ?memberOfLabel ?enwiki
    WHERE {
      {
        ?item wdt:P452 wd:Q189409 .
      } UNION {
        ?item wdt:P463 ?assoc .
        VALUES ?assoc { wd:Q8035947 wd:Q5412789 wd:Q1377832 }
      } UNION {
        ?item wdt:P31 wd:Q17104352 .
      }
      OPTIONAL {
        ?item wdt:P17 ?country .
        OPTIONAL { ?country wdt:P297 ?countryIso2 . }
      }
      OPTIONAL { ?item wdt:P571 ?inception . }
      OPTIONAL { ?item wdt:P576 ?dissolved . }
      OPTIONAL { ?item wdt:P856 ?website . }
      OPTIONAL { ?item wdt:P159 ?hq . }
      OPTIONAL { ?item wdt:P463 ?memberOf . }
      OPTIONAL {
        ?enwiki schema:about ?item ;
                schema:isPartOf <https://en.wikipedia.org/> .
      }
      OPTIONAL { ?item rdfs:label ?itemLabelEs FILTER(LANG(?itemLabelEs) = "es") . }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en,es,fr,de,it,pt". }
    }
    LIMIT 2000
    """
    fetch_and_save(
        sparql_endpoint,
        "wikidata_lottery_orgs.json",
        params={"query": q_orgs, "format": "json"},
        headers=WIKIDATA_HEADERS,
        timeout=90,
    )


if __name__ == "__main__":
    main()
