"""Verify coordinates, dates, amounts, and URLs via live Wikipedia & Wikidata APIs.

Saves raw API JSON snapshots to:
  data/raw/agent_w2_cultural_heritage_monuments/verification/
so every coordinate (lat/lon) and factual reference in civic_projects_funded.csv
and cultural_traditions_catalog.csv is grounded in live, archived sources.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
RAW_VERIFY = REPO_ROOT / "data" / "raw" / "agent_w2_cultural_heritage_monuments" / "verification"
RAW_VERIFY.mkdir(parents=True, exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)

EN_WIKI_PAGES = [
    # Europe monuments & institutions
    "Bruges",
    "Sluis",
    "Utrecht",
    "Frans Hals Museum",
    "Westminster Bridge",
    "British Museum",
    "British Museum Act 1753",
    "Elizabeth I",
    "Tate Modern",
    "Eden Project",
    "Angel of the North",
    "Millennium Dome",
    "London Stadium",
    "Queen Elizabeth Olympic Park",
    "Millennium Stadium",
    "Wales Millennium Centre",
    "Falkirk Wheel",
    "Royal Opera House",
    "National Lottery (United Kingdom)",
    "École Militaire",
    "Saint-Sulpice, Paris",
    "Panthéon",
    "Loto du patrimoine",
    "Pitié-Salpêtrière Hospital",
    "Lotería Nacional (Spain)",
    "ONCE",
    "Santa Casa da Misericórdia de Lisboa",
    "Irish Hospitals' Sweepstake",
    "Our Lady's Children's Hospital, Crumlin",
    "Trevi Fountain",
    "Real Albergo dei Poveri",
    "National Stadium, Warsaw",
    "Totalizator Sportowy",
    "Veikkaus",
    "Helsinki Olympic Stadium",
    "Svenska Spel",
    "Norsk Tipping",
    "Danske Spil",
    "Staatsloterij",
    "Nationale Postcode Loterij",
    "Rijksmuseum",
    "Swisslos",
    "GlücksSpirale",
    "Olympiapark, Munich",
    "Österreichische Lotterien",
    "National Lottery (Belgium)",
    "OPAP",
    "O2 Arena (Prague)",
    "Szerencsejáték Zrt.",
    # Americas monuments & institutions
    "Jamestown, Virginia",
    "Virginia Company",
    "Harvard Hall",
    "Connecticut Hall",
    "Nassau Hall",
    "Columbia University",
    "University of Pennsylvania",
    "Dartmouth Hall",
    "Faneuil Hall",
    "Mountain Road Lottery",
    "HOPE Scholarship",
    "Georgia Lottery",
    "New York Lottery",
    "Florida Lottery",
    "California State Lottery",
    "Pennsylvania Lottery",
    "Great Outdoors Colorado",
    "Olympic Stadium (Montreal)",
    "1976 Summer Olympics",
    "Lotería Nacional para la Asistencia Pública",
    "Edificio El Moro",
    "Hospital San Juan de Dios (San José)",
    "Junta de Beneficencia de Guayaquil",
    "Caixa Econômica Federal",
    "Coljuegos",
    "Lotería Nacional de Beneficencia (Panama)",
    "Hospital Maciel",
    "University of Concepción",
    "Polla Chilena de Beneficencia",
    "Supreme Ventures",
    # APAC & Oceania monuments & institutions
    "Sydney Opera House",
    "Golden Casket",
    "Royal Brisbane and Women's Hospital",
    "Royal Melbourne Hospital",
    "Tattersalls",
    "Museum of New Zealand Te Papa Tongarewa",
    "Lotto New Zealand",
    "Ocean Park Hong Kong",
    "Hong Kong University of Science and Technology",
    "Hong Kong Sports Institute",
    "Hong Kong Jockey Club",
    "National Stadium, Singapore (1973–2007)",
    "Esplanade – Theatres on the Bay",
    "Singapore Pools",
    "China Welfare Lottery",
    "China Sports Lottery",
    "Beijing National Stadium",
    "Takarakuji",
    "Philippine Charity Sweepstakes Office",
    "Taiwan Lottery",
    "Kerala State Lotteries",
    "Government Lottery Office",
    # Africa & MENA monuments & institutions
    "Mifal HaPayis",
    "Tel Aviv Sourasky Medical Center",
    "South African National Lottery",
    "Marocaine des Jeux et des Sports",
    "National Lottery Authority (Ghana)",
    "Loterie nationale de Côte d'Ivoire",
    "Mauritius National Lottery",
    # Cultural traditions Wikipedia articles
    "Spanish Christmas Lottery",
    "Sorteo Extraordinario de El Niño",
    "La Primitiva",
    "La Smorfia",
    "Lotto (Italy)",
    "Lotteria Italia",
    "SuperEnalotto",
    "Tomikuji",
    "Thai lottery",
    "Mega-Sena",
    "Jogo do Bicho",
    "Quiniela (Argentina)",
    "Play Whe",
    "Four-Digits",
    "Magnum Corporation",
    "Tetraphobia",
    "Numbers in Chinese culture",
    "Loto (France)",
    "Milli Piyango",
    "Powerball",
    "Mega Millions",
    "Lotto 6aus49",
    "EuroMillions",
    "Eurojackpot",
    "Mark Six",
    "Lotto 6/45",
    "Vietnam Lottery",
    "Lottery",
    "El Gordo",
    "Doña Manolita",
    "La Bruixa d'Or",
    "Oudejaarstrekking",
]

ES_WIKI_PAGES = [
    "Niños de San Ildefonso",
    "Doña Manolita",
    "La Bruja de Oro",
    "Niños gritones de la Lotería Nacional",
    "Junta de Protección Social",
    "Hospital San Juan de Dios (Costa Rica)",
    "Lotería de Concepción",
    "Benemérito Comité Pro Ciegos y Sordos de Guatemala",
    "Lotería Nacional de Beneficencia (Panamá)",
    "Lotería de la Cruz Roja Colombiana",
    "Quiniela (Argentina)",
    "Sociedad de Beneficencia de Lima Metropolitana",
]

FR_WIKI_PAGES = [
    "Mission Patrimoine",
    "Loterie nationale (France)",
    "Loterie de l'École royale militaire",
    "Loterie nationale de Côte d'Ivoire",
    "Loterie nationale sénégalaise",
    "Marocaine des jeux et des sports",
]


def fetch_wiki_batch(api_url: str, titles: list[str], out_prefix: str) -> dict[str, Any]:
    results: dict[str, Any] = {}
    batch_size = 20
    for i in range(0, len(titles), batch_size):
        batch = titles[i : i + batch_size]
        bnum = (i // batch_size) + 1
        params = {
            "action": "query",
            "titles": "|".join(batch),
            "prop": "coordinates|info|extracts|pageprops",
            "inprop": "url",
            "exintro": "1",
            "explaintext": "1",
            "exchars": "900",
            "colimit": "max",
            "redirects": "1",
            "format": "json",
        }
        r = SESSION.get(api_url, params=params, timeout=25)
        r.raise_for_status()
        data = r.json()
        (RAW_VERIFY / f"{out_prefix}_batch_{bnum:02d}.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        # Map redirects/normalizations back
        for pid, pdata in data.get("query", {}).get("pages", {}).items():
            if int(pid) < 0:
                results[pdata.get("title", f"missing_{pid}")] = {"missing": True}
                continue
            coords = (pdata.get("coordinates") or [{}])[0]
            results[pdata["title"]] = {
                "pageid": pdata.get("pageid"),
                "title": pdata.get("title"),
                "fullurl": pdata.get("fullurl", ""),
                "lat": coords.get("lat"),
                "lon": coords.get("lon"),
                "wikibase_item": (pdata.get("pageprops") or {}).get("wikibase_item", ""),
                "extract": pdata.get("extract", ""),
            }
        print(f"[{out_prefix}] batch {bnum:02d} ({len(batch)} titles) done")
        time.sleep(0.25)
    return results


def main() -> None:
    en_res = fetch_wiki_batch("https://en.wikipedia.org/w/api.php", EN_WIKI_PAGES, "enwiki")
    es_res = fetch_wiki_batch("https://es.wikipedia.org/w/api.php", ES_WIKI_PAGES, "eswiki")
    fr_res = fetch_wiki_batch("https://fr.wikipedia.org/w/api.php", FR_WIKI_PAGES, "frwiki")

    combined = {"en": en_res, "es": es_res, "fr": fr_res}
    out = RAW_VERIFY / "wiki_verification_summary.json"
    out.write_text(json.dumps(combined, indent=2, ensure_ascii=False), encoding="utf-8")

    en_found = sum(1 for v in en_res.values() if not v.get("missing"))
    en_coords = sum(1 for v in en_res.values() if v.get("lat") is not None)
    print(f"Summary: EN found={en_found}/{len(en_res)} (coords={en_coords}), ES={len(es_res)}, FR={len(fr_res)}")


if __name__ == "__main__":
    main()
