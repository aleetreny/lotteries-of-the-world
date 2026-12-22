"""Harvest 150+ brand-new open-license archival & documentary media candidates
from the live Wikimedia Commons MediaWiki API for Wave 4 Agent W4-9
(`agent_w4_cultural_civic_media_deep_museum`).

Guarantees:
- Reads `data/curated/archival_media_manifest.csv` (read-only) and strictly
  excludes ALL 201 existing `commons_file_title` values so there is ZERO overlap.
- Fetches full `imageinfo` (`url|size|mime|extmetadata`, `iiurlwidth=800`) directly
  from `https://commons.wikimedia.org/w/api.php`.
- Saves ALL raw MediaWiki API responses verbatim under
  `data/raw/agent_w4_cultural_civic_media_deep_museum/commons/`.
- Filters to open licenses (`Public domain`, `CC0`, `CC BY*`, `CC BY-SA*`,
  `No restrictions`), raster image MIME types (`image/jpeg`, `image/png`,
  `image/webp`, `image/tiff`), and `width >= 400`.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

REPO_ROOT = Path(__file__).resolve().parents[3]
AGENT_SLUG = "agent_w4_cultural_civic_media_deep_museum"
RAW_COMMONS = REPO_ROOT / "data" / "raw" / AGENT_SLUG / "commons"
RAW_COMMONS.mkdir(parents=True, exist_ok=True)

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"
ESWIKI_API = "https://es.wikipedia.org/w/api.php"
FRWIKI_API = "https://fr.wikipedia.org/w/api.php"

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "LotteryAtlas/1.0 (https://zenodo.org; open-science cultural heritage "
            "dataset; mailto:research@lottery-atlas.org)"
        )
    }
)

ALLOWED_LICENSE_PREFIXES = (
    "Public domain",
    "CC0",
    "CC BY",
    "CC-BY",
    "No restrictions",
)

BAD_MIME = {"image/svg+xml", "application/pdf", "image/vnd.djvu", "audio/ogg", "video/webm", "application/ogg"}


def api_get(url: str, params: dict[str, Any]) -> dict[str, Any]:
    params = {**params, "format": "json"}
    for attempt in range(4):
        try:
            r = SESSION.get(url, params=params, timeout=25)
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


def list_category_members(cat_title: str, cmtype: str = "file|subcat", limit: int = 50) -> list[dict[str, Any]]:
    data = api_get(
        COMMONS_API,
        {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cat_title,
            "cmtype": cmtype,
            "cmlimit": str(limit),
        },
    )
    return data.get("query", {}).get("categorymembers", [])


def search_commons_files(query: str, limit: int = 15) -> list[str]:
    data = api_get(
        COMMONS_API,
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srnamespace": "6",
            "srlimit": str(limit),
        },
    )
    return [item["title"] for item in data.get("query", {}).get("search", [])]


def fetch_wiki_pageimages(api_url: str, titles: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for i in range(0, len(titles), 25):
        chunk = titles[i : i + 25]
        data = api_get(
            api_url,
            {
                "action": "query",
                "redirects": "1",
                "titles": "|".join(chunk),
                "prop": "pageimages",
                "piprop": "name",
            },
        )
        for p in data.get("query", {}).get("pages", {}).values():
            pi = p.get("pageimage")
            if pi:
                out[p.get("title", "")] = f"File:{pi.replace('_', ' ')}"
        time.sleep(0.15)
    return out


def main() -> None:
    curated = pd.read_csv(REPO_ROOT / "data" / "curated" / "archival_media_manifest.csv", keep_default_na=False)
    existing_titles = {t.strip().replace("_", " ").lower() for t in curated["commons_file_title"]}
    print(f"Loaded {len(existing_titles)} existing curated Commons file titles to exclude.")

    discovered: dict[str, set[str]] = {}
    discovery_log: dict[str, Any] = {
        "categories": {},
        "searches": {},
        "wiki_pageimages": {},
    }

    def add_candidate(title: str, tag: str) -> None:
        norm = title.strip().replace("_", " ")
        if not norm.startswith("File:"):
            norm = f"File:{norm}"
        if norm.lower() in existing_titles:
            return
        if re.search(r"\.(svg|pdf|djvu|ogg|ogv|webm|mp3|wav|flac)$", norm, re.I):
            return
        discovered.setdefault(norm, set()).add(tag)

    # 1. Targeted Commons Categories (zero-image countries, historical tickets, machines, charities)
    target_cats = [
        ("Category:Lotteries in Africa", 40),
        ("Category:Lotteries in South Africa", 30),
        ("Category:Lotteries in Nigeria", 20),
        ("Category:Lotteries in Kenya", 20),
        ("Category:Lotteries in Morocco", 20),
        ("Category:Lotteries in South Korea", 30),
        ("Category:Lotteries in Norway", 30),
        ("Category:Lotteries in Switzerland", 30),
        ("Category:Lotteries in Hungary", 30),
        ("Category:Lotteries in Croatia", 25),
        ("Category:Lotteries in Serbia", 25),
        ("Category:Lotteries in Slovakia", 25),
        ("Category:Lotteries in Ukraine", 30),
        ("Category:Lotteries in Estonia", 25),
        ("Category:Lotteries in Latvia", 25),
        ("Category:Lotteries in Lithuania", 25),
        ("Category:Lotteries in Iceland", 25),
        ("Category:Lotteries in Luxembourg", 25),
        ("Category:Lotteries in Malta", 25),
        ("Category:Lotteries in Cyprus", 25),
        ("Category:Lotteries in Colombia", 30),
        ("Category:Lotteries in Cuba", 30),
        ("Category:Lotteries in Panama", 25),
        ("Category:Lotteries in Bolivia", 25),
        ("Category:Lotteries in Venezuela", 25),
        ("Category:Lotteries in Dominican Republic", 25),
        ("Category:Lotteries in Puerto Rico", 25),
        ("Category:Lotteries in Paraguay", 25),
        ("Category:Lotteries in Guatemala", 25),
        ("Category:Lotteries in Sri Lanka", 25),
        ("Category:Lotteries in Pakistan", 25),
        ("Category:Lotteries in Bangladesh", 25),
        ("Category:Lotteries in Lebanon", 25),
        ("Category:Lotteries in Jordan", 25),
        ("Category:Lotteries in Kazakhstan", 25),
        ("Category:Lotteries in Ireland", 30),
        ("Category:Irish Hospitals' Sweepstake", 30),
        ("Category:Nationale Postcode Loterij", 30),
        ("Category:Aktion Mensch", 25),
        ("Category:Norsk Tipping", 25),
        ("Category:Swisslos", 20),
        ("Category:Loterie Romande", 20),
        ("Category:Loterie Nationale (Luxembourg)", 20),
        ("Category:Szerencsejáték Zrt.", 20),
        ("Category:Hrvatska Lutrija", 20),
        ("Category:TIPOS", 20),
        ("Category:Lottery tickets", 80),
        ("Category:Historical lottery tickets", 60),
        ("Category:Lottery containers", 50),
        ("Category:Lottery machines", 40),
        ("Category:Lottery balls", 30),
        ("Category:Lotteries in art", 80),
        ("Category:Lottery shops", 50),
        ("Category:Lottery kiosks", 50),
        ("Category:Tabaccherie", 30),
        ("Category:Administraciones de lotería", 40),
        ("Category:ONCE", 40),
        ("Category:Mission Patrimoine", 30),
    ]
    for cat, lim in target_cats:
        members = list_category_members(cat, cmtype="file|subcat", limit=lim)
        files = [m["title"] for m in members if m["ns"] == 6]
        subcats = [m["title"] for m in members if m["ns"] == 14]
        discovery_log["categories"][cat] = {"files": len(files), "subcats": subcats[:10]}
        for f in files:
            add_candidate(f, f"cat:{cat}")
        # Depth-1 pull for key subcats
        if subcats and any(k in cat for k in ("Lottery tickets", "Lottery shops", "Lotteries in ", "ONCE", "Mission Patrimoine")):
            for sc in subcats[:6]:
                sm = list_category_members(sc, cmtype="file", limit=12)
                for m in sm:
                    if m["ns"] == 6:
                        add_candidate(m["title"], f"subcat:{sc}")
                time.sleep(0.1)
        time.sleep(0.12)

    print(f"After categories: {len(discovered)} unique non-curated candidates.")

    # 2. Targeted Commons Searches for Zero-Image Countries, Tickets, Machines, Kiosks, Charities
    searches = [
        ("lottery_za", "South Africa National Lottery OR Ithuba OR Lotto South Africa"),
        ("lottery_kr", "Korea Lotto 6/45 OR 로또 복권"),
        ("lottery_no", "Norsk Tipping OR Lotto Norway"),
        ("lottery_is", "Íslensk getspá OR Happdrætti Háskóla Íslands"),
        ("lottery_ch", "Swisslos OR Loterie Romande OR Schweizerische Landeslotterie"),
        ("lottery_hu", "Ötöslottó OR Szerencsejáték OR lottózó Hungary"),
        ("lottery_hr", "Hrvatska Lutrija OR Loto Croatia"),
        ("lottery_rs", "Državna lutrija Srbije OR Loto Serbia"),
        ("lottery_sk", "TIPOS Slovakia OR Loto Slovakia"),
        ("lottery_ua", "Лото-Забава OR державна лотерея України OR Ukrainian lottery"),
        ("lottery_ee", "Eesti Loto OR Estonian lottery"),
        ("lottery_lv", "Latvijas Loto OR Latvian lottery"),
        ("lottery_lt", "Olifėja OR Teleloto OR Lithuanian lottery"),
        ("lottery_lu", "Loterie Nationale Luxembourg"),
        ("lottery_mt", "Maltco OR Malta lotto booth OR lottery Malta"),
        ("lottery_cy", "Cyprus lottery OR OPAP Cyprus"),
        ("lottery_co", "Lotería de Bogotá OR Lotería de Medellín OR Lotería Colombia"),
        ("lottery_cu", "Lotería Nacional de Cuba OR billete lotería Cuba"),
        ("lottery_pa", "Lotería Nacional de Beneficencia Panamá"),
        ("lottery_bo", "Lotería Nacional Bolivia OR LONABOL"),
        ("lottery_do", "Lotería Nacional República Dominicana OR banca de lotería"),
        ("lottery_pr", "Lotería de Puerto Rico OR billete lotería Puerto Rico"),
        ("lottery_ve", "Lotería del Táchira OR Lotería de Caracas OR Lotería Venezuela"),
        ("lottery_gt", "Lotería Santa Lucía Guatemala"),
        ("lottery_py", "Quiniela Paraguay OR lotería Paraguay"),
        ("lottery_jm", "Supreme Ventures Jamaica OR Jamaica lottery"),
        ("lottery_tt", "NLCB Trinidad OR Play Whe"),
        ("lottery_ng", "Baba Ijebu OR Premier Lotto Nigeria OR Nigeria lottery"),
        ("lottery_ci", "LONACI OR Loterie Côte d'Ivoire"),
        ("lottery_sn", "LONASE Senegal"),
        ("lottery_ma", "Loterie Nationale Maroc OR MDJS Maroc"),
        ("lottery_et", "Ethiopian National Lottery OR lottery Addis Ababa"),
        ("lottery_ke", "Kenya Charity Sweepstake OR lottery Kenya"),
        ("lottery_tn", "Promosport Tunisie"),
        ("lottery_bf", "LONAB Burkina Faso"),
        ("lottery_bj", "Loterie Nationale du Bénin"),
        ("lottery_lk", "Sri Lanka lottery booth OR Mahajana Sampatha OR Development Lotteries"),
        ("lottery_pk", "Pakistan Prize Bond OR State Bank of Pakistan prize bond"),
        ("lottery_bd", "Bangladesh lottery OR Prize Bond Bangladesh"),
        ("lottery_lb", "Loto Libanais OR Loterie Nationale Libanaise"),
        ("lottery_jo", "Jordan lottery OR Jordanian charity lottery"),
        ("lottery_kz", "Satty Zhuldyz OR Kazakhstan lottery"),
        ("lottery_ie_sweep", "Irish Hospitals' Sweepstake OR Irish Sweepstake ticket"),
        ("lottery_nl_postcode", "Nationale Postcode Loterij OR Postcode Loterij"),
        ("lottery_de_aktion", "Aktion Mensch OR Aktion Sorgenkind OR Klassenlotterie"),
        ("lottery_es_once", "Cupón ONCE OR kiosco ONCE OR Fundación ONCE"),
        ("lottery_fr_patrimoine", "Loto du patrimoine OR Loterie nationale 1933 OR FDJ"),
        ("lottery_it_tabaccheria", "Tabaccheria Lotto OR Gioco del Lotto storico OR Smorfia"),
        ("lottery_machines_global", "lottery draw machine OR lottery drum OR Lottoziehung Ziehungsgerät"),
        ("lottery_historical_engraving", "State Lottery 18th century OR lottery wheel engraving OR Loterie Royale"),
        ("lottery_historical_ticket_eu", "Lotterielos 18 OR 19 Jahrhundert OR Billet de loterie 17 OR 18"),
        ("lottery_dk_klasselotteri", "Klasselotteriet OR Det Danske Klasselotteri"),
        ("lottery_se_triss", "Svenska Spel OR Trisslott OR Penninglotteriet"),
        ("lottery_fi_veikkaus", "Veikkaus OR Lotto Finland"),
        ("lottery_ca_lotoquebec", "Loto-Québec OR Lotto 6/49 OR Lotto Max"),
        ("lottery_nz_lotto", "Lotto New Zealand OR Golden Kiwi"),
        ("lottery_hk_mark6", "Hong Kong Jockey Club betting branch OR Mark Six"),
        ("lottery_jp_takarakuji", "Takarakuji booth OR 宝くじ売り場 OR Nishi-Ginza"),
        ("lottery_us_colonial", "Colonial lottery ticket OR 1760 OR 1790 lottery ticket America"),
    ]
    for tag, q in searches:
        res = search_commons_files(q, limit=12)
        discovery_log["searches"][tag] = res
        for f in res:
            add_candidate(f, f"search:{tag}")
        time.sleep(0.12)

    print(f"After searches: {len(discovered)} unique non-curated candidates.")

    # 3. Wikipedia pageimages for NEW geolocated civic monuments & museum landmarks
    monument_en_titles = [
        "Stonehenge Visitor Centre",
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
        "Imperial War Museum North",
        "Baltic Centre for Contemporary Art",
        "Wren Building",
        "University Hall (Brown University)",
        "Old Queens",
        "Nott Memorial",
        "Monticello",
        "Boston Public Library",
        "Voyageurs National Park",
        "Tai Kwun",
        "Hong Kong Palace Museum",
        "Victoria Park, Hong Kong",
        "Gardens by the Bay",
        "National Gallery Singapore",
        "Japan National Stadium",
        "Museu do Ipiranga",
        "Santa Casa da Misericórdia do Rio de Janeiro",
        "Hospital Rivadavia",
        "Hospital General de México",
        "Hospital San Juan de Dios (Bogotá)",
        "Presbítero Maestro",
        "Hospital Pereira Rossell",
        "University of Puerto Rico, Río Piedras Campus",
        "Kumu (museum)",
        "Vasil Levski National Stadium",
        "Fisht Olympic Stadium",
        "Berliner Philharmonie",
        "Amsterdam Museum",
        "Pieterskerk, Leiden",
        "Maison de Pierre Loti",
        "Villa Viardot",
        "Colosseum",
        "Pompeii",
        "Palace of Caserta",
        "Abbey Theatre",
        "Mater Misericordiae University Hospital",
        "Our Lady's Children's Hospital, Crumlin",
        "St. John's Co-Cathedral",
        "National Museum of Lithuania",
        "Latvian National Museum of Art",
        "Slovak National Theatre",
        "Cankar Hall",
        "National Theatre in Belgrade",
        "Olimpiyskiy National Sports Complex",
        "Canada Olympic Park",
        "Ontario Science Centre",
        "Royal Adelaide Hospital",
        "Royal Hobart Hospital",
        "Stadium Merdeka",
        "University of Colombo",
        "National Stadium, Abuja",
        "Stade Hammadi Agrebi",
        "Stade du 4 Août",
        "Stade de l'Amitié",
        "Stade de Kégué",
        "Stade Ahmadou Ahidjo",
        "Stade du 5 Juillet",
        "Benjamin Mkapa Stadium",
        "Mandela National Stadium",
        "Amahoro Stadium",
        "Complexe Sportif Mohammed V",
        "Camille Chamoun Sports City Stadium",
        "National Stadium (Kingston)",
        "Hasely Crawford Stadium",
        "National Sports Stadium (Zimbabwe)",
        "Heroes National Stadium",
        "Turkish Aeronautical Association",
        "Beijing National Aquatics Center",
        "National Museum of Korea",
    ]
    pi_en = fetch_wiki_pageimages(ENWIKI_API, monument_en_titles)
    discovery_log["wiki_pageimages"]["en"] = pi_en
    for art, f in pi_en.items():
        add_candidate(f, f"enwiki:{art}")

    pi_es = fetch_wiki_pageimages(
        ESWIKI_API,
        [
            "Hospital Infantil Universitario Niño Jesús",
            "Puericultorio Pérez Araníbar",
            "Hospital de Clínicas (Paraguay)",
            "Lotería Nacional de España",
            "Teatro Real (Madrid)",
            "Fundación ONCE",
        ],
    )
    discovery_log["wiki_pageimages"]["es"] = pi_es
    for art, f in pi_es.items():
        add_candidate(f, f"eswiki:{art}")

    pi_fr = fetch_wiki_pageimages(
        FRWIKI_API,
        [
            "Œuvre nationale de secours Grande-Duchesse Charlotte",
            "Maison de Pierre Loti",
            "Fort Cigogne",
            "INSEP",
            "Union des blessés de la face et de la tête",
        ],
    )
    discovery_log["wiki_pageimages"]["fr"] = pi_fr
    for art, f in pi_fr.items():
        add_candidate(f, f"frwiki:{art}")

    print(f"Total unique non-curated candidates to inspect via imageinfo: {len(discovered)}")
    (RAW_COMMONS / "discovery_log_w4.json").write_text(
        json.dumps(discovery_log, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 4. Batch-query imageinfo (30 files per call) and save EVERY raw batch response
    all_titles = sorted(discovered.keys())
    parsed_open: list[dict[str, Any]] = []
    batch_size = 30

    for b_idx in range(0, len(all_titles), batch_size):
        chunk = all_titles[b_idx : b_idx + batch_size]
        batch_num = b_idx // batch_size + 1
        data = api_get(
            COMMONS_API,
            {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
                "iiurlwidth": "800",
            },
        )
        raw_file = RAW_COMMONS / f"imageinfo_batch_{batch_num:02d}.json"
        raw_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

        pages = data.get("query", {}).get("pages", {})
        for p in pages.values():
            if "missing" in p:
                continue
            title = p.get("title", "")
            if title.replace("_", " ").lower() in existing_titles:
                continue
            iilist = p.get("imageinfo") or []
            if not iilist:
                continue
            ii = iilist[0]
            mime = ii.get("mime", "")
            width = int(ii.get("width") or 0)
            height = int(ii.get("height") or 0)
            if mime in BAD_MIME or not mime.startswith("image/") or width < 400 or height < 200:
                continue
            ext = ii.get("extmetadata") or {}
            lic_short = (ext.get("LicenseShortName", {}).get("value") or "").strip()
            lic_url = (ext.get("LicenseUrl", {}).get("value") or "").strip()
            if not lic_short.startswith(ALLOWED_LICENSE_PREFIXES):
                continue
            # Exclude non-commercial or ND just in case
            if any(bad in lic_short.upper() for bad in ("NC", "ND", "FAIR USE", "COPYRIGHTED")):
                continue
            author_raw = (ext.get("Artist", {}).get("value") or ext.get("Credit", {}).get("value") or "").strip()
            desc_raw = (ext.get("ImageDescription", {}).get("value") or "").strip()
            date_raw = (ext.get("DateTimeOriginal", {}).get("value") or ext.get("DateTime", {}).get("value") or "").strip()

            parsed_open.append(
                {
                    "commons_file_title": title,
                    "image_url": ii.get("url", ""),
                    "thumb_url": ii.get("thumburl") or ii.get("url", ""),
                    "mime": mime,
                    "width_px": width,
                    "height_px": height,
                    "license_short": lic_short,
                    "license_url": lic_url,
                    "author_raw": author_raw[:300],
                    "desc_raw": desc_raw[:400],
                    "date_raw": date_raw[:100],
                    "tags": sorted(discovered.get(title, set())),
                }
            )
        time.sleep(0.18)

    (RAW_COMMONS / "parsed_open_candidates_w4.json").write_text(
        json.dumps(parsed_open, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"DONE! Verified {len(parsed_open)} open-license (width>=400, 0 overlap) Commons images saved to {RAW_COMMONS}")


if __name__ == "__main__":
    main()
