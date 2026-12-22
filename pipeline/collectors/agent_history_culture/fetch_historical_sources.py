"""Fetch verbatim archival historical & cultural reference extracts from Wikipedia MediaWiki API
(EN, ES, FR — CC BY-SA 4.0) and Wikidata SPARQL (CC0 1.0) for Lottery Atlas timeline & country
cultural enrichment.

Writes:
  - data/raw/agent_history_culture/historical/wikipedia_*.json
  - data/raw/agent_history_culture/historical/wikidata_lottery_entities.json
  - data/raw/agent_history_culture/historical/_manifest_entries.json
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from pipeline.schema import build_source_entry

AGENT_SLUG = "agent_history_culture"
RAW_DIR = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "historical"
RAW_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "LotteryAtlas/1.0 (https://github.com/aleetreny/lottery; mailto:lottery-atlas@ucl.ac.uk)"
}
WIKIDATA_SPARQL = "https://query.wikidata.org/sparql"

EN_WIKI_TITLES: list[str] = [
    # Core global & European
    "Lottery",
    "Keno",
    "Lotto",
    "Staatsloterij",
    "Spanish_Christmas_Lottery",
    "Lotería_Nacional",
    "ONCE",
    "Santa_Casa_da_Misericórdia",
    "Française_des_Jeux",
    "SuperEnalotto",
    "Smorfia",
    "National_Lottery_(United_Kingdom)",
    "Irish_Hospitals'_Sweepstake",
    "National_Lottery_(Ireland)",
    "1980_Pennsylvania_Lottery_scandal",
    "Hot_Lotto_fraud_scandal",
    "Louisiana_State_Lottery_Company",
    "Cash_WinFall",
    "Draft_lottery_(1969)",
    "Powerball",
    "Mega_Millions",
    "New_Hampshire_Lottery",
    "EuroMillions",
    "Eurojackpot",
    "Vikinglotto",
    "Lotto_6/49",
    "Lotto_Max",
    "Lotteries_in_Canada",
    "Lotteries_in_the_United_States",
    "Lotteries_in_Australia",
    "Lotteries_in_China",
    "Svenska_Spel",
    "Norsk_Tipping",
    "Veikkaus",
    "Danske_Spil",
    "OPAP",
    "Milli_Piyango",
    "Mifal_HaPayis",
    "Allwyn",
    "Belgian_National_Lottery",
    "Lotto_6_aus_49",
    "Sisal_(company)",
    "Mega-Sena",
    "Caixa_Econômica_Federal",
    "Takarakuji",
    "Mark_Six",
    "Government_Lottery_Office",
    "Singapore_Pools",
    "Kerala_State_Lotteries",
    "Magnum_Corporation",
    "Sports_Toto",
    "Sydney_Opera_House",
    "The_Lott",
    "Lotto_New_Zealand",
    "Powerball_(Australia)",
    "Golden_Kiwi",
    "South_African_National_Lottery",
    "Philippine_Charity_Sweepstakes_Office",
    "Bulgarian_Sports_Totalizator",
    "Virginia_Company",
    "Giacomo_Casanova",
    "Voltaire",
    "World_Lottery_Association",
    "European_Lotteries",
]

ES_WIKI_TITLES: list[str] = [
    "Lotería_Nacional_de_España",
    "Lotería_Primitiva_de_España",
    "Sorteo_Extraordinario_de_Navidad",
    "Sorteo_Extraordinario_de_El_Niño",
    "Lotería_Nacional_(México)",
    "Lotería_Nacional_(Argentina)",
    "Polla_Chilena_de_Beneficencia",
    "Lotería_de_Concepción",
    "Lotería_Nacional_(Ecuador)",
    "Lotería_Nacional_de_Beneficencia_(Panamá)",
    "Lotería_Nacional_(República_Dominicana)",
    "Lotería_de_Cundinamarca",
    "La_Tinka",
    "Lotería_Nacional_de_Cuba",
    "Lotería_Nacional_de_Beneficencia_(El_Salvador)",
    "Junta_de_Protección_Social",
    "Lotería_de_Santa_Lucía",
    "Dirección_Nacional_de_Loterías_y_Quinielas",
    "Organización_Nacional_de_Ciegos_Españoles",
]

FR_WIKI_TITLES: list[str] = [
    "Loterie_nationale_(France)",
    "Loterie_de_l'École_militaire",
    "Loterie_nationale_(Belgique)",
    "Loterie_romande",
    "Loterie_nationale_de_Côte_d'Ivoire",
    "Loterie_nationale_(Maroc)",
    "Loterie_nationale_sénégalaise",
    "Loterie_nationale_du_Bénin",
    "Loterie_nationale_burkinabè",
    "Loterie_nationale_du_Togo",
    "Loto_(jeu)",
    "EuroMillions",
]


def fetch_wiki_batch(lang: str, titles: list[str]) -> dict[str, Any]:
    api = f"https://{lang}.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "prop": "extracts|info",
        "inprop": "url",
        "exintro": "1",
        "explaintext": "1",
        "redirects": "1",
        "titles": "|".join(titles),
    }
    resp = requests.get(api, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()


def fetch_wikidata_lotteries() -> dict[str, Any]:
    sparql = """
    SELECT DISTINCT ?item ?itemLabel ?countryLabel ?iso2 ?inception ?website WHERE {
      { ?item wdt:P31/wdt:P279* wd:Q189409. }
      UNION
      { ?item wdt:P31/wdt:P279* wd:Q13479982. }
      OPTIONAL { ?item wdt:P17 ?country. OPTIONAL { ?country wdt:P297 ?iso2. } }
      OPTIONAL { ?item wdt:P571 ?inception. }
      OPTIONAL { ?item wdt:P856 ?website. }
      SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
    }
    LIMIT 600
    """
    resp = requests.get(
        WIKIDATA_SPARQL,
        params={"query": sparql, "format": "json"},
        headers={
            "User-Agent": HEADERS["User-Agent"],
            "Accept": "application/sparql-results+json",
        },
        timeout=45,
    )
    resp.raise_for_status()
    return resp.json()


def main() -> None:
    # Clean old batch files before fresh write
    for old in RAW_DIR.glob("wikipedia_*.json"):
        old.unlink()

    manifest_entries: list[dict[str, Any]] = []
    total_valid = 0

    for lang, title_list in [("en", EN_WIKI_TITLES), ("es", ES_WIKI_TITLES), ("fr", FR_WIKI_TITLES)]:
        batch_size = 20
        for i in range(0, len(title_list), batch_size):
            chunk = title_list[i : i + batch_size]
            bnum = (i // batch_size) + 1
            try:
                data = fetch_wiki_batch(lang, chunk)
            except Exception as e:
                print(f"  [WARN] {lang}.wikipedia batch {bnum} failed: {e}")
                continue
            pages = (data.get("query") or {}).get("pages") or []
            valid_pages = [p for p in pages if not p.get("missing")]
            total_valid += len(valid_pages)
            fname = f"wikipedia_{lang}_batch_{bnum:02d}.json"
            out_path = RAW_DIR / fname
            out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            manifest_entries.append(
                build_source_entry(
                    source_id=f"agent_history_culture_wiki_{lang}_{bnum:02d}",
                    agent_slug=AGENT_SLUG,
                    title=f"Wikipedia ({lang.upper()}) MediaWiki API — National Lottery Articles Batch {bnum:02d}",
                    url=f"https://{lang}.wikipedia.org/w/api.php?action=query&prop=extracts|info&titles={requests.utils.quote('|'.join(chunk))}",
                    local_path=out_path,
                    license_or_terms="CC BY-SA 4.0 (Wikipedia)",
                    zenodo_tier="open_cc",
                    record_count=len(valid_pages),
                    notes=f"Verbatim {lang.upper()} Wikipedia extracts and canonical URLs for {len(valid_pages)}/{len(chunk)} historical/national lottery articles.",
                )
            )
            print(f"  [{lang.upper()}:{bnum:02d}] {len(valid_pages)}/{len(chunk)} articles archived -> {fname}")
            time.sleep(0.25)

    print(f"Total multilingual Wikipedia reference articles archived: {total_valid}")

    wd_path = RAW_DIR / "wikidata_lottery_entities.json"
    if not wd_path.exists():
        print("Querying Wikidata SPARQL...")
        wd_data = fetch_wikidata_lotteries()
        wd_path.write_text(json.dumps(wd_data, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        wd_data = json.loads(wd_path.read_text(encoding="utf-8"))
    bindings = (wd_data.get("results") or {}).get("bindings") or []
    manifest_entries.append(
        build_source_entry(
            source_id="agent_history_culture_wikidata_lotteries",
            agent_slug=AGENT_SLUG,
            title="Wikidata SPARQL — Structured Global Lottery Entities & Inception Dates",
            url=WIKIDATA_SPARQL,
            local_path=wd_path,
            license_or_terms="CC0 1.0 Public Domain (Wikidata)",
            zenodo_tier="open_public_domain",
            record_count=len(bindings),
            notes="Structured Wikidata QIDs, ISO2 country codes, inception dates, and official websites for lotteries worldwide.",
        )
    )
    print(f"Wikidata SPARQL rows archived: {len(bindings)}")

    sidecar_path = RAW_DIR / "_manifest_entries.json"
    sidecar_path.write_text(json.dumps(manifest_entries, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(manifest_entries)} historical manifest entries.")


if __name__ == "__main__":
    main()
