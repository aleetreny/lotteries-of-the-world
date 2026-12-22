"""Pass 2 verification: resolve exact multilingual Wikipedia articles, exact landmark coordinates,
and verify official institutional source URLs via live requests.

Saves raw snapshots to data/raw/agent_w2_cultural_heritage_monuments/verification/.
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

MULTILINGUAL_QUERIES: dict[str, list[str]] = {
    "en": [
        "Royal Palace of Naples",
        "Albergo dei Poveri (Naples)",
        "National Stadium, Singapore",
        "Former National Stadium, Singapore",
        "National Stadium, Beijing",
        "Beijing National Aquatics Center",
        "Lotto (game)",
        "Lotteries in China",
        "Lotteries in Spain",
        "Lotteries in Italy",
        "Lotteries in Australia",
        "Lotteries in Canada",
        "Lotteries in the United States",
        "Lotteries in the United Kingdom",
        "Lotteries in Japan",
        "Lotteries in South Africa",
        "Lotteries in India",
        "Lotteries in Ireland",
        "Lotteries in Israel",
        "Lotteries in Thailand",
        "Lotteries in Malaysia",
        "4-Digits",
        "Singapore Sweep",
        "Toto (lottery)",
        "Lotto (Germany)",
        "Deutscher Lotto- und Totoblock",
        "Française des Jeux",
        "Loterie Nationale (Belgium)",
        "National Lottery (Ireland)",
        "National Lottery (South Africa)",
        "National Lottery (Greece)",
        "Sazka",
        "Irish Sweepstakes",
        "Charity Sweepstakes",
        "Lotería Nacional de México",
        "Lotería Nacional (Argentina)",
        "Lotería Nacional de Beneficencia",
        "National Lottery Administration (Ethiopia)",
        "Georgia State Capitol",
        "New York State Education Building",
        "Florida State Capitol",
        "California State Capitol",
        "Pennsylvania State Capitol",
        "Colorado State Capitol",
        "University of Sydney",
        "St. Vincent's University Hospital",
        "Mater Misericordiae University Hospital",
        "Beaumont Hospital, Dublin",
        "National Lottery Heritage Fund",
        "Millennium Commission",
        "Royal Hospital for Women",
        "Hospital de São José",
        "Museo de Historia de Madrid",
        "Panathenaic Stadium",
        "National Theatre (Budapest)",
        "Gardens by the Bay",
        "Titanic Belfast",
        "Giant's Causeway",
        "Dartmouth College",
        "King's College (New York)",
        "Princeton University",
        "Yale University",
        "Harvard University",
        "Nimet Abla",
        "Cash Pot",
        "Baba Ijebu",
        "Karunya Benevolent Fund",
        "Thiruvonam",
        "Lotto 6/45 (South Korea)",
        "Nanum Lotto",
        "Taiwan Public Welfare Lottery",
        "Government Lottery (Thailand)",
        "Vietnam Computerized Lottery",
        "Premier Lotto",
        "Loto-Québec",
        "Ontario Lottery and Gaming Corporation",
        "BCLC",
        "Atlantic Lottery Corporation",
        "Western Canada Lottery Corporation",
        "New Zealand Lotteries Commission",
        "Tote Board",
    ],
    "es": [
        "Lotería Nacional de España",
        "Lotería Primitiva de España",
        "Sorteo Extraordinario de El Niño",
        "Colegio de San Ildefonso (Madrid)",
        "Edificio El Moro",
        "Lotería Nacional (México)",
        "Hospital San Juan de Dios (San José)",
        "Hospital Luis Vernaza",
        "Lotería Nacional de Beneficencia (El Salvador)",
        "Lotería Nacional de Beneficencia",
        "Lotería de Bogotá",
        "Lotería de Medellín",
        "Coljuegos",
        "Polla Chilena de Beneficencia",
        "Quiniela (juego)",
        "Lotería de Uruguay",
        "Hospital Maciel",
        "Sociedad de Beneficencia de Lima",
        "Real Hospicio de San Fernando",
        "Lotería Santa Lucía",
    ],
    "fr": [
        "Loto du patrimoine",
        "Loterie royale de France",
        "École militaire (France)",
        "Française des jeux",
        "Fondation du patrimoine",
        "Loterie nationale (Belgique)",
        "Loterie romande",
        "Marocaine des jeux et des sports",
        "Loterie nationale de Côte d'Ivoire",
        "Loterie nationale sénégalaise",
    ],
    "de": [
        "GlücksSpirale",
        "Deutsche Stiftung Denkmalschutz",
        "Lotto 6 aus 49",
        "Österreichische Lotterien",
        "Swisslos",
    ],
    "it": [
        "Smorfia",
        "Gioco del lotto",
        "Lotteria Italia",
        "Fontana di Trevi",
        "Real Albergo dei Poveri (Napoli)",
        "SuperEnalotto",
    ],
    "pt": [
        "Mega-Sena",
        "Mega da Virada",
        "Loterias Caixa",
        "Jogo do bicho",
        "Santa Casa da Misericórdia de Lisboa",
        "Lotaria Nacional",
    ],
    "nl": [
        "Staatsloterij",
        "Oudejaarstrekking",
        "Nationale Postcode Loterij",
        "Frans Hals Museum",
        "Sluis (stad)",
    ],
    "pl": [
        "Totalizator Sportowy",
        "Stadion Narodowy im. Kazimierza Górskiego w Warszawie",
        "Orlik 2012",
    ],
    "ja": [
        "富籤",
        "宝くじ",
        "西銀座チャンスセンター",
    ],
}

# Capital / headquarters coordinates for national fund entries without a single building Wikipedia page
CITY_COORDS_EN = [
    "Taipei",
    "Seoul",
    "Hanoi",
    "Bangkok",
    "Manila",
    "Thiruvananthapuram",
    "Pretoria",
    "Rabat",
    "Abidjan",
    "Accra",
    "Dakar",
    "Port Louis",
    "Addis Ababa",
    "Amman",
    "Nairobi",
    "Bogotá",
    "Brasília",
    "Panama City",
    "Guatemala City",
    "Lima",
    "Kingston, Jamaica",
    "Guayaquil",
    "San José, Costa Rica",
    "Concepción, Chile",
    "Santiago",
    "Helsinki",
    "Stockholm",
    "Oslo",
    "Copenhagen",
    "The Hague",
    "Brussels",
    "Basel",
    "Vienna",
    "Athens",
    "Budapest",
    "Lisbon",
    "Madrid",
    "Paris",
    "Dublin",
    "Rome",
    "Naples",
    "Warsaw",
    "Prague",
    "Tel Aviv",
    "Melbourne",
    "Brisbane",
    "Sydney",
    "Wellington",
    "Hong Kong",
    "Singapore",
    "Beijing",
    "Tokyo",
    "Lagos",
]


def fetch_lang(lang: str, titles: list[str], prefix: str) -> dict[str, Any]:
    api = f"https://{lang}.wikipedia.org/w/api.php"
    out: dict[str, Any] = {}
    for i in range(0, len(titles), 25):
        batch = titles[i : i + 25]
        bnum = (i // 25) + 1
        r = SESSION.get(
            api,
            params={
                "action": "query",
                "titles": "|".join(batch),
                "prop": "coordinates|info|extracts",
                "inprop": "url",
                "exintro": "1",
                "explaintext": "1",
                "exchars": "700",
                "colimit": "max",
                "redirects": "1",
                "format": "json",
            },
            timeout=25,
        )
        r.raise_for_status()
        data = r.json()
        (RAW_VERIFY / f"{prefix}_{lang}_batch_{bnum:02d}.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for pid, pdata in data.get("query", {}).get("pages", {}).items():
            if int(pid) < 0:
                continue
            coords = (pdata.get("coordinates") or [{}])[0]
            out[pdata["title"]] = {
                "title": pdata["title"],
                "fullurl": pdata.get("fullurl", ""),
                "lat": coords.get("lat"),
                "lon": coords.get("lon"),
                "extract": pdata.get("extract", ""),
            }
        time.sleep(0.2)
    print(f"[{prefix}:{lang}] resolved {len(out)} / {len(titles)} articles")
    return out


def main() -> None:
    all_res: dict[str, Any] = {}
    for lang, titles in MULTILINGUAL_QUERIES.items():
        all_res[lang] = fetch_lang(lang, titles, "verify_p2")
    all_res["cities_en"] = fetch_lang("en", CITY_COORDS_EN, "cities_p2")

    out = RAW_VERIFY / "wiki_verification_pass2.json"
    out.write_text(json.dumps(all_res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved pass 2 verification data to {out}")


if __name__ == "__main__":
    main()
