"""Live API verification script for Wave 4 Agent W4-9
(`agent_w4_cultural_civic_media_deep_museum`):

1. Queries Crossref REST API & OpenAlex API for exact peer-reviewed DOIs,
   publication metadata, and citations backing our 24 new museum dossiers.
2. Queries Wikipedia MediaWiki API (multi-lingual) for exact WGS84 coordinates
   (`lat`, `lon`), canonical article URLs, and introductory extracts for all
   candidate new civic monuments, cultural traditions, and historical events.

All raw API responses are stored verbatim in
`data/raw/agent_w4_cultural_civic_media_deep_museum/` for SHA-256 provenance.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_cultural_civic_media_deep_museum"
RAW_VERIFY = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "verification"
RAW_ACADEMIC = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "academic"
RAW_VERIFY.mkdir(parents=True, exist_ok=True)
RAW_ACADEMIC.mkdir(parents=True, exist_ok=True)

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)


def get_json(url: str, params: dict[str, Any] | None = None, timeout: int = 25) -> dict[str, Any]:
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=timeout)
            if r.status_code in (429, 503):
                time.sleep(2.0 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except Exception as exc:
            if attempt == 3:
                print(f"  WARN failed {url}: {exc}")
                return {}
            time.sleep(1.5 * (attempt + 1))
    return {}


# ---------------------------------------------------------------------------
# 1. ACADEMIC DOIs VIA CROSSREF & OPENALEX
# ---------------------------------------------------------------------------
ACADEMIC_QUERIES: list[tuple[str, str]] = [
    ("golosov_2024_qje", "How Americans Respond to Idiosyncratic and Exogenous Changes in Household Wealth and Unearned Income Golosov"),
    ("kearney_2005_jpube", "State Lotteries and Consumer Behavior Melissa Schettini Kearney"),
    ("gardner_oswald_2007_jhe", "Money and mental wellbeing: A longitudinal study of medium-sized lottery wins Gardner Oswald"),
    ("apouey_clark_2015_he", "Winning Big but Feeling No Better? The Effect of Lottery Prizes on Physical and Mental Health Apouey Clark"),
    ("farrell_morgenroth_walker_1999_ej", "A Time Series Analysis of U.K. Lottery Sales: Long and Short Run Price Elasticities Farrell Walker"),
    ("berry_berry_1990_apsr", "State Lottery Adoptions as Policy Innovations: An Event History Analysis Berry Berry"),
    ("zeelenberg_pieters_2004_obhdp", "Consequences of regret aversion in real life: The case of the Dutch postcode lottery Zeelenberg Pieters"),
    ("kearney_tufano_guryan_hurst_2011_pls", "Making Savers Winners: An Overview of Prize-Linked Savings Products Kearney Tufano"),
    ("cole_iverson_tufano_2022_pls", "Can Gambling Increase Savings? Empirical Evidence on Prize-Linked Savings Accounts Cole Iverson Tufano"),
    ("cook_clotfelter_1993_aer", "The Peculiar Scale Economies of Lotto Cook Clotfelter"),
    ("clotfelter_cook_1989_selling_hope", "Selling Hope: State Lotteries in America Clotfelter Cook"),
    ("spain_2013_lottery_tax_gravamen", "lottery tax Spain El Gordo 20% 2013 Gravamen Especial"),
    ("spain_lottery_tax_garcia_rodriguez", "Taxation of lottery prizes Spain demand elasticity"),
    ("china_2015_online_lottery_ban", "China online lottery suspension ban 2015 welfare sports lottery sales"),
    ("dutch_postcode_lottery_followup_2018", "Dutch Postcode Lottery charity OR neighbor OR consumption OR regret 2018 2019 2020"),
    ("dutch_postcode_lottery_van_de_ven", "postcode lottery social comparison OR anticipated regret van de Ven"),
    ("irish_hospitals_sweepstake_coleman", "Irish Hospitals' Sweepstake Marie Coleman"),
    ("jefferson_monticello_lottery", "Thomas Jefferson lottery Monticello Thoughts on Lotteries"),
    ("numbers_racket_legal_lottery_us", "illegal numbers game legal state lottery New York New Jersey"),
    ("lottoland_secondary_lottery_australia", "secondary lottery betting Lottoland regulation Australia"),
    ("uk_national_lottery_allwyn_camelot", "UK National Lottery fourth licence Camelot Allwyn Gambling Commission"),
    ("sydney_opera_house_lottery", "Sydney Opera House lottery New South Wales financing"),
    ("india_lotteries_regulation_act_kerala", "Kerala state lottery Lotteries Regulation Act India"),
    ("denmark_klasselotteriet_class_lottery", "Klasselotteriet Denmark class lottery"),
]


def fetch_academic() -> None:
    crossref_results: dict[str, Any] = {}
    openalex_results: dict[str, Any] = {}

    for key, query in ACADEMIC_QUERIES:
        cr = get_json(
            "https://api.crossref.org/works",
            params={"query": query, "rows": 4, "select": "DOI,title,author,published-print,published-online,container-title,type"},
        )
        items = cr.get("message", {}).get("items", [])
        crossref_results[key] = items
        top = items[0] if items else {}
        t_str = (top.get("title") or [""])[0][:70]
        print(f"[Crossref] {key:38s} -> {top.get('DOI','NONE'):32s} | {t_str}")
        time.sleep(0.15)

        oa = get_json(
            "https://api.openalex.org/works",
            params={"search": query, "per-page": 3, "select": "id,doi,title,publication_year,primary_location,cited_by_count"},
        )
        openalex_results[key] = oa.get("results", [])
        time.sleep(0.12)

    (RAW_ACADEMIC / "crossref_w4_verification.json").write_text(
        json.dumps(crossref_results, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (RAW_ACADEMIC / "openalex_w4_verification.json").write_text(
        json.dumps(openalex_results, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# ---------------------------------------------------------------------------
# 2. WIKIPEDIA COORDINATES & FACT SNAPSHOTS FOR NEW CIVIC MONUMENTS & CASES
# ---------------------------------------------------------------------------
EN_WIKI_TITLES: list[str] = [
    # UK Lottery-Funded Landmarks (NEW vs W2)
    "Stonehenge",
    "Jodrell Bank Observatory",
    "BFI Southbank",
    "Titanic Belfast",
    "Giant's Causeway",
    "SS Great Britain",
    "Kelvingrove Art Gallery and Museum",
    "Bletchley Park",
    "The Lowry",
    "Gateshead Millennium Bridge",
    "National Space Centre",
    "Dynamic Earth, Edinburgh",
    "London Eye",
    "Imperial War Museum North",
    "Baltic Centre for Contemporary Art",
    "Wembley Stadium",
    # US Colonial & Modern Lottery-Funded Landmarks (NEW vs W2)
    "College of William & Mary",
    "Brown University",
    "Rutgers University",
    "Old Queens",
    "Union College",
    "Nott Memorial",
    "St. John's College (Annapolis/Santa Fe)",
    "Oregon Watershed Enhancement Board",
    "Boston Public Library",
    "Voyageurs National Park",
    "University of Georgia",
    "Georgia State University",
    "University of Florida",
    "Monticello",
    # Spain (NEW vs W2)
    "Hospital Infantil Universitario Niño Jesús",
    "Teatro Real",
    "Real Casa de la Moneda",
    "Museo del Prado",
    # France (NEW vs W2)
    "Maison de Pierre Loti",
    "Villa Viardot",
    "Fort Cigogne",
    "Guedelon Castle",
    "Union des Blessés de la Face et de la Tête",
    "INSEP",
    # Italy (NEW vs W2)
    "Colosseum",
    "Pompeii",
    "Palace of Caserta",
    "Herculaneum",
    "St Mark's Basilica",
    # Germany / Netherlands / Belgium / Nordics / Europe (NEW vs W2)
    "Berliner Philharmonie",
    "Aktion Mensch",
    "Deutsche Fernsehlotterie",
    "Amsterdam Museum",
    "Pieterskerk, Leiden",
    "Kumu (museum)",
    "Vasil Levski National Stadium",
    "Fisht Olympic Stadium",
    "Oeuvre Nationale de Secours Grande-Duchesse Charlotte",
    "Abbey Theatre",
    "Our Lady's Children's Hospital, Crumlin",
    "Mater Misericordiae University Hospital",
    "Beaumont Hospital, Dublin",
    "National Museum of Lithuania",
    "Latvian National Museum of Art",
    "Slovak National Theatre",
    "Cankar Hall",
    "Maksimir Stadium",
    "National Theatre in Belgrade",
    "St. John's Co-Cathedral",
    "Eleftheria Square",
    "Turkish Aeronautical Association",
    "Atatürk Cultural Center",
    "Olimpiyskiy National Sports Complex",
    # Asia-Pacific (NEW vs W2)
    "Tai Kwun",
    "Hong Kong Palace Museum",
    "Victoria Park, Hong Kong",
    "Gardens by the Bay",
    "National Gallery Singapore",
    "National Museum of Singapore",
    "Japan National Stadium",
    "Tokyo National Museum",
    "University of Malaya Medical Centre",
    "Stadium Merdeka",
    "University of Colombo",
    "National Museum of Korea",
    "National Stadium (Beijing)",
    "Beijing National Aquatics Center",
    "Perth Concert Hall",
    "Royal Adelaide Hospital",
    "Royal Hobart Hospital",
    "Canada Olympic Park",
    "Ontario Science Centre",
    "University of the West Indies",
    # Latin America & Caribbean (NEW vs W2)
    "Museu do Ipiranga",
    "Santa Casa da Misericórdia do Rio de Janeiro",
    "Hospital Rivadavia",
    "Hospital General de México",
    "Hospital San Juan de Dios (Bogotá)",
    "Hospital Rosales",
    "Presbítero Maestro",
    "Hospital Pereira Rossell",
    "University of Puerto Rico, Río Piedras Campus",
    "Hospital de Clínicas (Asunción)",
    "Hospital Roberto Gilbert",
    "Teatro Municipal de Santiago",
    "National Stadium (Kingston)",
    "Hasely Crawford Stadium",
    # Africa & MENA (NEW vs W2)
    "National Stadium, Abuja",
    "Stade Hammadi Agrebi",
    "Stade du 4 Août",
    "Stade de l'Amitié",
    "Stade de Kégué",
    "Stade du 26 Mars",
    "Stade Ahmadou Ahidjo",
    "Stade du 5 Juillet",
    "Benjamin Mkapa Stadium",
    "Mandela National Stadium",
    "Amahoro Stadium",
    "Independence Stadium (Namibia)",
    "National Sports Stadium (Zimbabwe)",
    "Heroes National Stadium",
    "National Stadium (Botswana)",
    "Complexe Sportif Mohammed V",
    "Red Cross of Cape Verde",
    "Camille Chamoun Sports City Stadium",
    # Key Case & Tradition Articles
    "Irish Hospitals' Sweepstake",
    "Premium Bond",
    "New Hampshire Lottery",
    "Numbers game",
    "Klasselotteriet",
    "Lotteries in India",
    "Lottoland",
    "Allwyn Entertainment",
    "Norsk Tipping",
    "Lotto Max",
    "Lotto 6/49",
    "Joan R. Ginther",
    "Sydney Opera House",
    "South Carolina Education Lottery",
    "La Charada",
    "Boledo",
    "Prize Bond",
    "Tombola",
    "Nationale Postcode Loterij",
    "Lotería Nacional (Spain)",
]

ES_WIKI_TITLES: list[str] = [
    "Hospital Infantil Universitario Niño Jesús",
    "Fundación ONCE del Perro Guía",
    "Lotería Nacional de España",
    "Hospital General de México",
    "Hospital Rivadavia",
    "Hospital de Clínicas (Paraguay)",
    "Puericultorio Pérez Araníbar",
    "Hospital Nacional Rosales",
    "Hospital San Juan de Dios (Bogotá)",
    "Lotería Nacional de Beneficencia (El Salvador)",
    "Patronato Nacional de la Infancia (Honduras)",
    "Lotería Nacional (Nicaragua)",
    "Lotería Nacional (República Dominicana)",
    "Lotería Nacional de Beneficencia y Salubridad",
    "La charada",
]

FR_WIKI_TITLES: list[str] = [
    "Mission Patrimoine",
    "Maison de Pierre Loti",
    "Villa Viardot",
    "Union des blessés de la face et de la tête",
    "Loterie nationale (Luxembourg)",
    "Œuvre nationale de secours Grande-Duchesse Charlotte",
    "Loterie nationale burkinabè",
    "Loterie nationale du Bénin",
    "Loterie nationale togolaise",
    "Promosport",
    "Pari sportif algérien",
    "Pari mutuel urbain camerounais",
    "Loterie nationale (Maroc)",
    "Loterie nationale de Guinée",
    "Pacifique des jeux",
]

IT_WIKI_TITLES: list[str] = [
    "Gioco del lotto",
    "Tombola",
    "Colosseo",
    "Scavi archeologici di Pompei",
    "Reggia di Caserta",
]


def fetch_wiki_batch(lang: str, titles: list[str], out_name: str) -> None:
    api = f"https://{lang}.wikipedia.org/w/api.php"
    all_pages: dict[str, Any] = {}
    batch_size = 20
    for i in range(0, len(titles), batch_size):
        chunk = titles[i : i + batch_size]
        data = get_json(
            api,
            params={
                "action": "query",
                "format": "json",
                "redirects": "1",
                "titles": "|".join(chunk),
                "prop": "coordinates|info|extracts",
                "inprop": "url",
                "exintro": "1",
                "explaintext": "1",
                "exchars": "500",
                "colimit": "50",
            },
        )
        pages = data.get("query", {}).get("pages", {})
        for pid, pinfo in pages.items():
            title = pinfo.get("title", f"missing_{pid}")
            all_pages[title] = pinfo
        time.sleep(0.2)

    out_path = RAW_VERIFY / out_name
    out_path.write_text(json.dumps(all_pages, ensure_ascii=False, indent=2), encoding="utf-8")
    n_coords = sum(1 for v in all_pages.values() if v.get("coordinates"))
    n_found = sum(1 for v in all_pages.values() if "missing" not in v)
    print(f"[{lang}wiki] Saved {len(all_pages)} entries ({n_found} found, {n_coords} with coords) -> {out_path.name}")


def main() -> None:
    print("=== 1. Fetching Crossref & OpenAlex academic verification ===")
    fetch_academic()
    print("\n=== 2. Fetching Wikipedia coordinates & fact verification ===")
    fetch_wiki_batch("en", EN_WIKI_TITLES, "enwiki_monuments_and_cases.json")
    fetch_wiki_batch("es", ES_WIKI_TITLES, "eswiki_monuments_and_traditions.json")
    fetch_wiki_batch("fr", FR_WIKI_TITLES, "frwiki_monuments_and_africa.json")
    fetch_wiki_batch("it", IT_WIKI_TITLES, "itwiki_lotto_heritage.json")


if __name__ == "__main__":
    main()
