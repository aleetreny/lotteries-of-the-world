"""Fast standalone multi-lingual Wikipedia API verifier for Wave 4 Agent W4-9:
fetches exact WGS84 coordinates (lat, lon), canonical URLs, pageimages, and
introductory extracts for all candidate new civic monuments, traditions, and
historical events, saving verbatim JSON in data/raw/.../verification/.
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

EN_TITLES = [
    # UK
    "Stonehenge", "Jodrell Bank Observatory", "BFI Southbank", "Titanic Belfast",
    "Giant's Causeway", "SS Great Britain", "Kelvingrove Art Gallery and Museum",
    "Bletchley Park", "The Lowry", "Gateshead Millennium Bridge", "National Space Centre",
    "Dynamic Earth, Edinburgh", "Imperial War Museum North", "Baltic Centre for Contemporary Art",
    "Wembley Stadium",
    # US
    "College of William & Mary", "Brown University", "Rutgers University", "Old Queens",
    "Union College", "Nott Memorial", "St. John's College (Annapolis/Santa Fe)",
    "Boston Public Library", "Voyageurs National Park", "University of Georgia",
    "University of Florida", "Monticello", "Oregon State Capitol", "Minnesota State Capitol",
    "Arizona State Capitol", "Texas State Capitol", "Michigan State Capitol",
    # Spain / France / Italy / Ireland / Germany / Netherlands
    "Hospital Infantil Universitario Niño Jesús", "Teatro Real", "Real Casa de la Moneda",
    "Maison de Pierre Loti", "Villa Viardot", "Fort Cigogne", "INSEP",
    "Colosseum", "Pompeii", "Palace of Caserta", "Herculaneum",
    "Berliner Philharmonie", "Amsterdam Museum", "Pieterskerk, Leiden",
    "Abbey Theatre", "Our Lady's Children's Hospital, Crumlin",
    "Mater Misericordiae University Hospital", "Beaumont Hospital, Dublin",
    # Central/Eastern/Northern/Southern Europe
    "Kumu (museum)", "Vasil Levski National Stadium", "Fisht Olympic Stadium",
    "National Museum of Lithuania", "Latvian National Museum of Art",
    "Slovak National Theatre", "Cankar Hall", "Maksimir Stadium",
    "National Theatre in Belgrade", "St. John's Co-Cathedral", "Eleftheria Square",
    "Atatürk Cultural Center", "Olimpiyskiy National Sports Complex",
    "Luxembourg City", "Gibraltar", "Mariehamn",
    # Asia-Pacific & Canada
    "Tai Kwun", "Hong Kong Palace Museum", "Victoria Park, Hong Kong",
    "Gardens by the Bay", "National Gallery Singapore", "National Museum of Singapore",
    "Japan National Stadium", "University of Malaya Medical Centre", "Stadium Merdeka",
    "University of Colombo", "National Museum of Korea", "Beijing National Aquatics Center",
    "Perth Concert Hall", "Royal Adelaide Hospital", "Royal Hobart Hospital",
    "Canada Olympic Park", "Ontario Science Centre", "Astana Arena",
    # Latin America & Caribbean
    "Museu do Ipiranga", "Santa Casa da Misericórdia do Rio de Janeiro",
    "Hospital Rivadavia", "Hospital General de México", "Hospital San Juan de Dios (Bogotá)",
    "Hospital Rosales", "Presbítero Maestro", "Hospital Pereira Rossell",
    "University of Puerto Rico, Río Piedras Campus", "Hospital de Clínicas (Asunción)",
    "National Stadium (Kingston)", "Hasely Crawford Stadium", "Kensington Oval",
    "Hospital Escuela Universitario", "Estadio Nacional Dennis Martínez",
    "Hospital Dr. Francisco Moscoso Puello", "Hospital de Clínicas (La Paz)",
    # Africa & MENA
    "Moshood Abiola National Stadium", "Stade Hammadi Agrebi", "Stade du 4 Août",
    "Stade de l'Amitié", "Stade de Kégué", "Stade du 26 Mars",
    "Stade Ahmadou Ahidjo", "Stade du 5 Juillet", "Benjamin Mkapa Stadium",
    "Mandela National Stadium", "Amahoro Stadium", "Independence Stadium (Namibia)",
    "National Sports Stadium (Zimbabwe)", "National Heroes Stadium",
    "National Stadium (Botswana)", "Stade Mohammed V",
    "Camille Chamoun Sports City Stadium", "FNB Stadium", "Moi International Sports Centre",
    "Stade Léopold Sédar Senghor", "Stade Félix Houphouët-Boigny",
    "Praia", "Maputo", "Niamey", "Banjul", "Freetown", "Monrovia", "Conakry",
]

ES_TITLES = [
    "Hospital Infantil Universitario Niño Jesús",
    "Fundación ONCE del Perro Guía",
    "Hospital General de México",
    "Hospital Rivadavia",
    "Hospital de Clínicas (Paraguay)",
    "Puericultorio Pérez Araníbar",
    "Hospital Nacional Rosales",
    "Hospital San Juan de Dios (Bogotá)",
    "Hospital Escuela (Honduras)",
    "Lotería Nacional de Beneficencia (El Salvador)",
    "Lotería Nacional de Beneficencia y Salubridad",
    "Lotería Nacional (República Dominicana)",
    "Lotería Nacional (Nicaragua)",
]

FR_TITLES = [
    "Maison de Pierre Loti",
    "Villa Viardot",
    "Union des blessés de la face et de la tête",
    "Œuvre nationale de secours Grande-Duchesse Charlotte",
    "Loterie nationale burkinabè",
    "Loterie nationale du Bénin",
    "Loterie nationale togolaise",
    "Promosport",
    "Pari sportif algérien",
]


def fetch_wiki(lang: str, titles: list[str], out_name: str) -> None:
    api = f"https://{lang}.wikipedia.org/w/api.php"
    out: dict[str, Any] = {}
    for i in range(0, len(titles), 25):
        chunk = titles[i : i + 25]
        r = SESSION.get(
            api,
            params={
                "action": "query",
                "format": "json",
                "redirects": "1",
                "titles": "|".join(chunk),
                "prop": "coordinates|info|pageimages",
                "inprop": "url",
                "piprop": "name",
                "colimit": "50",
            },
            timeout=20,
        )
        r.raise_for_status()
        for pid, pinfo in r.json().get("query", {}).get("pages", {}).items():
            out[pinfo.get("title", f"missing_{pid}")] = pinfo
        time.sleep(0.15)
    p = RAW_VERIFY / out_name
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    n_found = sum(1 for v in out.values() if "missing" not in v)
    n_coords = sum(1 for v in out.values() if v.get("coordinates"))
    print(f"[{lang}wiki] {n_found}/{len(out)} found, {n_coords} with exact coords -> {p.name}")


def main() -> None:
    fetch_wiki("en", EN_TITLES, "enwiki_coords_w4.json")
    fetch_wiki("es", ES_TITLES, "eswiki_coords_w4.json")
    fetch_wiki("fr", FR_TITLES, "frwiki_coords_w4.json")


if __name__ == "__main__":
    main()
